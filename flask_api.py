from flask import Flask, request, jsonify, make_response
from flask_cors import CORS
import pandas as pd
import os
import time
import traceback
import smtplib
from dotenv import load_dotenv
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from langchain_groq import ChatGroq
from langchain.schema import HumanMessage, SystemMessage
import io
from email.mime.base import MIMEBase
from email import encoders
from models import EmailRecord, ScheduledEmail, OpenTracking, EmailOpenEvent, get_db, create_tables, get_current_time_ist, ClickTracking, EmailClickEvent, SMSRecord, WhatsAppRecord, ScheduledSMS, ScheduledWhatsApp
from sqlalchemy.orm import Session
from datetime import datetime
import uuid
import json
import pytz
from flask_apscheduler import APScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
import csv
import re
from flask import redirect
from twilio.rest import Client

print("Starting Flask API server initialization...")

# Load environment variables
load_dotenv()
groq_api_key = os.getenv("GROQ_API_KEY")
sender_email = os.getenv("ZOHO_EMAIL")
sender_password = os.getenv("ZOHO_APP_PASSWORD")

# Twilio credentials
twilio_account_sid = os.getenv("TWILIO_ACCOUNT_SID")
twilio_auth_token = os.getenv("TWILIO_AUTH_TOKEN")
twilio_phone_number = os.getenv("TWILIO_PHONE_NUMBER", "+19783387343")

# Initialize Twilio client
twilio_client = None
if twilio_account_sid and twilio_auth_token:
    try:
        twilio_client = Client(twilio_account_sid, twilio_auth_token)
        print("✅ Twilio client initialized successfully")
    except Exception as e:
        print(f"❌ Failed to initialize Twilio client: {e}")
        twilio_client = None
else:
    print("⚠️ Twilio credentials not found in environment; SMS and WhatsApp sending are disabled")

# Debug environment variables
print(f"GROQ_API_KEY loaded: {'Yes' if groq_api_key else 'No'}")
print(f"ZOHO_EMAIL loaded: {'Yes' if sender_email else 'No'}")
print(f"ZOHO_APP_PASSWORD loaded: {'Yes' if sender_password else 'No'}")
print(f"TWILIO_ACCOUNT_SID loaded: {'Yes' if twilio_account_sid else 'No'}")
print(f"TWILIO_AUTH_TOKEN loaded: {'Yes' if twilio_auth_token else 'No'}")
print(f"TWILIO_PHONE_NUMBER loaded: {'Yes' if twilio_phone_number else 'No'}")

# Create database tables if they don't exist
print("Creating database tables if they don't exist...")
create_tables()
print("Database tables created successfully")

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes
# CSV logging helpers
def append_csv_row(file_path, headers, row_dict):
    """Append a row to CSV, creating file with headers if it does not exist."""
    try:
        file_exists = os.path.exists(file_path)
        os.makedirs(os.path.dirname(file_path) or '.', exist_ok=True)
        with open(file_path, mode='a', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=headers)
            if not file_exists:
                writer.writeheader()
            writer.writerow({key: row_dict.get(key) for key in headers})
    except Exception as e:
        # Logging should never break main flow
        print(f"Warning: failed to append CSV row to {file_path}: {e}")


print("Loading email template...")
# Load email template
try:
    # Try different encodings in order of likelihood
    encodings = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252']
    template = None
    last_error = None
    
    for encoding in encodings:
        try:
            with open("email/email_template_prompt.txt", "r", encoding=encoding) as f:
                template = f.read()
            print(f"Email template loaded successfully with {encoding} encoding")
            break
        except UnicodeDecodeError as e:
            last_error = e
            continue
    
    if template is None:
        raise last_error or Exception("Failed to read file with any encoding")

except Exception as e:
    print(f"Error loading email template: {e}")
    template = "Write a business development email to {company_name}. The contact person is {contact_person}. They are in the {sector} sector. Here is their profile: {profile}"

print("Loading SMS template...")
# Load SMS template
try:
    encodings = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252']
    sms_template = None
    last_error = None
    
    for encoding in encodings:
        try:
            with open("sms/sms_template_prompt.txt", "r", encoding=encoding) as f:
                sms_template = f.read()
            print(f"SMS template loaded successfully with {encoding} encoding")
            break
        except UnicodeDecodeError as e:
            last_error = e
            continue
    
    if sms_template is None:
        raise last_error or Exception("Failed to read SMS template file with any encoding")

except Exception as e:
    print(f"Error loading SMS template: {e}")
    sms_template = "Write a brief SMS to {contact_person} at {company_name} in the {sector} sector. Profile: {profile}"

print("Loading WhatsApp template...")
# Load WhatsApp template
try:
    encodings = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252']
    whatsapp_template = None
    last_error = None
    
    for encoding in encodings:
        try:
            with open("whatsapp/whatsapp_template_prompt.txt", "r", encoding=encoding) as f:
                whatsapp_template = f.read()
            print(f"WhatsApp template loaded successfully with {encoding} encoding")
            break
        except UnicodeDecodeError as e:
            last_error = e
            continue
    
    if whatsapp_template is None:
        raise last_error or Exception("Failed to read WhatsApp template file with any encoding")

except Exception as e:
    print(f"Error loading WhatsApp template: {e}")
    whatsapp_template = "Write a WhatsApp message to {contact_person} at {company_name} in the {sector} sector. Profile: {profile}"

# Function to generate personalized email using Groq
def generate_email(row, custom_prompt=""):
    try:
        print(f"Generating email for: {row.get('Contact Person', 'Unknown contact')}")
        prompt = template.format(
            company_name=row.get("Name of the Exhibitor", "your company"),
            contact_person=row.get("Contact Person", "there"),
            sector=row.get("Sector", "your industry"),
            profile=row.get("Profile", "your company profile")
        )
        
        # Add custom prompt if provided
        if custom_prompt:
            prompt += f"\n\nAdditional instructions: {custom_prompt}"

        messages = [
            SystemMessage(content="You are an expert email writer for business communication."),
            HumanMessage(content=prompt)
        ]

        # Initialize Groq Chat model
        print("Initializing Groq Chat model...")
        chat = ChatGroq(
            groq_api_key=os.getenv("GROQ_API_KEY"),
            model_name="llama-3.1-70b"
        )

        print("Calling Groq API...")
        response = chat(messages)
        email_text = response.content.strip()

        # Clean generic intro line if present
        lines = email_text.splitlines()
        if lines and "business development email" in lines[0].lower():
            email_text = "\n".join(lines[1:]).strip()

        print("Email generated successfully")
        return email_text

    except Exception as e:
        print(f"❌ Error generating email: {e}")
        traceback.print_exc()
        return "Hi, I wanted to reach out regarding a potential collaboration opportunity."

# Function to generate personalized SMS using Groq
def generate_sms(row, custom_prompt=""):
    try:
        print(f"Generating SMS for: {row.get('Contact Person', 'Unknown contact')}")
        prompt = sms_template.format(
            company_name=row.get("Name of the Exhibitor", "your company"),
            contact_person=row.get("Contact Person", "there"),
            sector=row.get("Sector", "your industry"),
            profile=row.get("Profile", "your company profile")
        )
        
        # Add custom prompt if provided
        if custom_prompt:
            prompt += f"\n\nAdditional instructions: {custom_prompt}"

        messages = [
            SystemMessage(content="You are an expert SMS writer for business communication. Keep messages concise and under 320 characters when possible."),
            HumanMessage(content=prompt)
        ]

        # Initialize Groq Chat model
        print("Initializing Groq Chat model for SMS...")
        chat = ChatGroq(
            groq_api_key=os.getenv("GROQ_API_KEY"),
            model_name="llama-3.1-70b"
        )

        print("Calling Groq API for SMS...")
        response = chat(messages)
        sms_text = response.content.strip()

        # Clean generic intro line if present
        lines = sms_text.splitlines()
        if lines and ("sms" in lines[0].lower() or "message" in lines[0].lower()):
            sms_text = "\n".join(lines[1:]).strip()

        print("SMS generated successfully")
        return sms_text

    except Exception as e:
        print(f"❌ Error generating SMS: {e}")
        traceback.print_exc()
        return f"Hi {row.get('Contact Person', 'there')}, I wanted to reach out regarding a potential collaboration opportunity. Book a call: https://calendly.com/scalixitydevops/meet"

# Function to generate personalized WhatsApp using Groq
def generate_whatsapp(row, custom_prompt=""):
    try:
        print(f"Generating WhatsApp message for: {row.get('Contact Person', 'Unknown contact')}")
        prompt = whatsapp_template.format(
            company_name=row.get("Name of the Exhibitor", "your company"),
            contact_person=row.get("Contact Person", "there"),
            sector=row.get("Sector", "your industry"),
            profile=row.get("Profile", "your company profile")
        )
        
        # Add custom prompt if provided
        if custom_prompt:
            prompt += f"\n\nAdditional instructions: {custom_prompt}"

        messages = [
            SystemMessage(content="You are an expert WhatsApp message writer for business communication. Keep messages conversational and engaging."),
            HumanMessage(content=prompt)
        ]

        # Initialize Groq Chat model
        print("Initializing Groq Chat model for WhatsApp...")
        chat = ChatGroq(
            groq_api_key=os.getenv("GROQ_API_KEY"),
            model_name="llama-3.1-70b"
        )

        print("Calling Groq API for WhatsApp...")
        response = chat(messages)
        whatsapp_text = response.content.strip()

        # Clean generic intro line if present
        lines = whatsapp_text.splitlines()
        if lines and ("whatsapp" in lines[0].lower() or "message" in lines[0].lower()):
            whatsapp_text = "\n".join(lines[1:]).strip()

        print("WhatsApp message generated successfully")
        return whatsapp_text

    except Exception as e:
        print(f"❌ Error generating WhatsApp message: {e}")
        traceback.print_exc()
        return f"Hi {row.get('Contact Person', 'there')}, I wanted to reach out regarding a potential collaboration opportunity. Book a call: https://calendly.com/scalixitydevops/meet"

# Function to append Calendly link to email message
def append_calendly_link(message_body, contact_person):
    calendly_link = "https://calendly.com/scalixitydevops/meet"
    friendly_line = (
        f"\n\nIf you're interested in scheduling a meeting, please use this link to book a time that works for you: "
        f"{calendly_link}\n\nLooking forward to connecting, {contact_person}!"
    )
    
    # Split the message into body and closing
    if "Warm regards," in message_body:
        parts = message_body.split("Warm regards,")
        message_body = parts[0].strip() + friendly_line + "\n\nWarm regards," + parts[1]
    else:
        message_body = message_body.strip() + friendly_line
    
    return message_body

# Email sending function (Zoho-compatible)
def send_email(to_email, contact_person, generated_message, sender_email, sender_password, attachment=None, row=None):
    db = None
    try:
        print(f"Sending email to {to_email}...")
        smtp_server = "smtp.zoho.in"
        smtp_port = 587
        company_name = row.get("Name of the Exhibitor", "your company")
        sector_name = row.get("Sector", "your sector")
        subject = f"Scalixity can help {company_name} scale faster in {sector_name}"

        # Generate a unique tracking token per email
        base_url = os.getenv("API_BASE_URL", "http://localhost:8000")
        tracking_token = uuid.uuid4().hex
        tracking_url = f"{base_url}/track/{tracking_token}.png"

        # Detect and rewrite links to tracked redirect URLs (both in plain and HTML)
        url_pattern = re.compile(r"https?://[\w\-._~:/?#\[\]@!$&'()*+,;=%]+", re.IGNORECASE)
        found_urls = list(dict.fromkeys(url_pattern.findall(generated_message)))  # unique in order
        click_token_by_url = {u: uuid.uuid4().hex for u in found_urls}
        def to_tracked(u: str) -> str:
            return f"{base_url}/click/{click_token_by_url[u]}"
        rewritten_plain = generated_message
        for u in found_urls:
            rewritten_plain = rewritten_plain.replace(u, to_tracked(u))

        # Build a multipart email with plain text and HTML (with tracking pixel)
        msg = MIMEMultipart('mixed')
        msg["From"] = sender_email
        msg["To"] = to_email
        msg["Subject"] = subject

        alt_part = MIMEMultipart('alternative')
        # Plain text
        alt_part.attach(MIMEText(rewritten_plain, 'plain'))
        # HTML version with tracking pixel and clickable links
        # Convert URLs in HTML by turning them into anchor tags if not already
        html_body_text = rewritten_plain
        html_body_text = re.sub(url_pattern, lambda m: f"<a href=\"{m.group(0)}\">{m.group(0)}</a>", html_body_text)
        html_body = (
            f"<html><body><pre style=\"font-family:inherit; white-space:pre-wrap;\">{html_body_text}</pre>"
            f"<img src=\"{tracking_url}\" alt=\"\" width=\"1\" height=\"1\" style=\"display:none;\" /></body></html>"
        )
        alt_part.attach(MIMEText(html_body, 'html'))
        msg.attach(alt_part)

        # Attach file if provided
        attachment_name = None
        if attachment:
            try:
                print(f"Processing attachment: {attachment.filename}")
                # Read the file content first to check if it's valid
                file_content = attachment.read()
                if not file_content:
                    print(f"Warning: Empty attachment file {attachment.filename}")
                
                # Reset file pointer after reading
                attachment.seek(0)
                
                # Get file extension and determine content type
                filename = attachment.filename
                file_ext = filename.split('.')[-1].lower()
                
                # Map common file extensions to MIME types
                mime_types = {
                    'pdf': 'application/pdf',
                    'doc': 'application/msword',
                    'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                    'xls': 'application/vnd.ms-excel',
                    'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                    'jpg': 'image/jpeg',
                    'jpeg': 'image/jpeg',
                    'png': 'image/png'
                }
                
                content_type = mime_types.get(file_ext, 'application/octet-stream')
                
                part = MIMEBase(content_type.split('/')[0], content_type.split('/')[1])
                part.set_payload(file_content)
                encoders.encode_base64(part)
                part.add_header('Content-Disposition', f'attachment; filename="{filename}"')
                msg.attach(part)
                attachment_name = filename
                print(f"Successfully attached {filename}")
                
            except Exception as e:
                print(f"Error processing attachment: {e}")
                # Continue sending email without attachment rather than failing completely
                traceback.print_exc()

        print(f"Connecting to SMTP server {smtp_server}:{smtp_port}...")
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            print("Logging in to SMTP server...")
            server.login(sender_email, sender_password)
            print("Sending email...")
            server.sendmail(sender_email, to_email, msg.as_string())

        print(f"✅ Email sent to {contact_person} ({to_email})")
        
        # Save successful email record to database
        db = next(get_db())
        # Map CSV columns to database fields
        mobile_value = None
        profile_value = None
        
        # Try different possible column names for mobile
        for mobile_col in ["Mobile", "Mobile Number", "mobile", "Contact No", "Phone"]:
            if mobile_col in row:
                mobile_value = row[mobile_col]
                break
                
        # Try different possible column names for profile
        for profile_col in ["Profile", "Company Profile", "profile", "Description", "About"]:
            if profile_col in row:
                profile_value = row[profile_col]
                break
                
        print("DEBUG: Creating email record with data:", {
            'recipient_email': to_email,
            'company_name': company_name,
            'contact_person': contact_person,
            'mobile_number': mobile_value,
            'profile': profile_value,
            'sector': sector_name,
            'state': row.get("State", None)
        })
        
        email_record = EmailRecord(
            recipient_email=to_email,
            company_name=company_name,
            contact_person=contact_person,
            mobile_number=mobile_value,
            profile=profile_value,
            sector=sector_name,
            state=row.get("State", None),
            success=True,
            attachment_name=attachment_name
        )
        db.add(email_record)
        db.commit()
        db.refresh(email_record)

        # Persist tracking token mapped to this email record (open pixel)
        tracking_row = OpenTracking(token=tracking_token, email_record_id=email_record.id)
        db.add(tracking_row)
        
        # Persist click tracking tokens for each unique URL
        for original_url, token in click_token_by_url.items():
            db.add(ClickTracking(token=token, email_record_id=email_record.id, destination_url=original_url))
        db.commit()
        print(f"✅ Email record and tracking tokens saved to database")

        # Append email send log (success)
        try:
            send_log_headers = [
                'timestamp', 'recipient_email', 'company_name', 'contact_person',
                'sector', 'state', 'success', 'error_message', 'attachment_name',
                'email_record_id', 'tracking_token'
            ]
            append_csv_row(
                file_path=os.path.join('logs', 'email_send_log.csv'),
                headers=send_log_headers,
                row_dict={
                    'timestamp': datetime.now().isoformat(),
                    'recipient_email': to_email,
                    'company_name': company_name,
                    'contact_person': contact_person,
                    'sector': sector_name,
                    'state': row.get("State", None) if isinstance(row, dict) else None,
                    'success': True,
                    'error_message': None,
                    'attachment_name': attachment_name,
                    'email_record_id': email_record.id,
                    'tracking_token': tracking_token,
                }
            )
        except Exception as _:
            pass
        return True

    except Exception as e:
        error_message = str(e)
        print(f"❌ Failed to send email to {contact_person} ({to_email}): {error_message}")
        traceback.print_exc()
        
        # Save failed email record to database
        try:
            if db is None:
                db = next(get_db())
            
            # Initialize mobile_value and profile_value here
            mobile_value = None
            profile_value = None
            
            # Try different possible column names for mobile
            if isinstance(row, dict):
                for mobile_col in ["Mobile", "Mobile Number", "mobile", "Contact No", "Phone"]:
                    if mobile_col in row:
                        mobile_value = row[mobile_col]
                        break
                        
                # Try different possible column names for profile
                for profile_col in ["Profile", "Company Profile", "profile", "Description", "About"]:
                    if profile_col in row:
                        profile_value = row[profile_col]
                        break
                
                state_value = row.get("State", None)
            elif row is not None:
                # Handle pandas Series object
                for mobile_col in ["Mobile", "Mobile Number", "mobile", "Contact No", "Phone"]:
                    if mobile_col in row.index:
                        mobile_value = row[mobile_col]
                        break
                        
                # Try different possible column names for profile
                for profile_col in ["Profile", "Company Profile", "profile", "Description", "About"]:
                    if profile_col in row.index:
                        profile_value = row[profile_col]
                        break
                
                state_value = row.get("State", None) if "State" in row.index else None
            else:
                state_value = None
            
            email_record = EmailRecord(
                recipient_email=to_email,
                company_name=company_name,
                contact_person=contact_person,
                mobile_number=mobile_value,
                profile=profile_value,
                sector=sector_name,
                state=state_value,
                success=False,
                error_message=error_message,
                attachment_name=attachment_name if 'attachment_name' in locals() else None
            )
            db.add(email_record)
            db.commit()
            print(f"✅ Failed email record saved to database")
        except Exception as db_error:
            print(f"❌ Failed to save failed email record: {db_error}")
            traceback.print_exc()
            if db:
                db.rollback()
        finally:
            # Append email send log (failure)
            try:
                send_log_headers = [
                    'timestamp', 'recipient_email', 'company_name', 'contact_person',
                    'sector', 'state', 'success', 'error_message', 'attachment_name',
                    'email_record_id', 'tracking_token'
                ]
                append_csv_row(
                    file_path=os.path.join('logs', 'email_send_log.csv'),
                    headers=send_log_headers,
                    row_dict={
                        'timestamp': datetime.now().isoformat(),
                        'recipient_email': to_email,
                        'company_name': company_name,
                        'contact_person': contact_person,
                        'sector': sector_name,
                        'state': row.get("State", None) if isinstance(row, dict) else None,
                        'success': False,
                        'error_message': error_message,
                        'attachment_name': attachment_name if 'attachment_name' in locals() else None,
                        'email_record_id': email_record.id if 'email_record' in locals() and getattr(email_record, 'id', None) else None,
                        'tracking_token': tracking_token if 'tracking_token' in locals() else None,
                    }
                )
            except Exception as _:
                pass
        return False
            
    finally:
        if db:
            db.close()

@app.route('/send-emails', methods=['POST'])
def send_emails():
    print(f"Received request with form data: {request.form}")
    print(f"Files: {request.files}")
    
    prompt = request.form.get('prompt', '')
    sector = request.form.get('sector', '')
    state = request.form.get('state', '')
    
    print(f"Parsed parameters: prompt='{prompt}', sector='{sector}', state='{state}'")
    
    # Validate environment variables
    if not all([groq_api_key, sender_email, sender_password]):
        error_msg = "Missing environment variables. Please check your .env file."
        print(f"Error: {error_msg}")
        return jsonify({"detail": error_msg}), 500
    
    try:
        # Process the uploaded CSV file or use the default one
        if 'recipients_csv' in request.files and request.files['recipients_csv'].filename:
            file = request.files['recipients_csv']
            print(f"Reading uploaded CSV file: {file.filename}")
            df = pd.read_csv(file, 
                           delimiter=',',
                           quotechar='"',
                           quoting=csv.QUOTE_MINIMAL,
                           encoding='utf-8')
            print("DEBUG: CSV columns found:", df.columns.tolist())
            print("DEBUG: Column dtypes:", df.dtypes.to_dict())
            print("DEBUG: First row data:", df.iloc[0].to_dict())
            print("DEBUG: Sample of mobile and profile data:")
            for idx, row in df.head().iterrows():
                print(f"Row {idx}:")
                print(f"  Mobile: {row.get('Mobile', 'Not found')} (type: {type(row.get('Mobile', None))})")
                print(f"  Profile: {row.get('Profile', 'Not found')} (type: {type(row.get('Profile', None))})")
            df = df.dropna(subset=["Email"])
            print(f"CSV file loaded with {len(df)} rows after dropna")
        else:
            print("Using default CSV file...")
            df = pd.read_csv("email_data.csv").dropna(subset=["Email", "Profile", "Sector", "State"])
            print(f"Default CSV file loaded with {len(df)} rows")
            print("CSV columns:", df.columns.tolist())  # Debug: Print column names
            print("First row of data:", df.iloc[0].to_dict())  # Debug: Print first row
        
        # Check for attachment
        attachment = request.files.get('attachment')

        # Apply filters if provided
        if sector:
            print(f"Filtering by sector: {sector}")
            df = df[df["Sector"].str.lower() == sector.lower()]
        if state:
            print(f"Filtering by state: {state}")
            df = df[df["State"].str.lower() == state.lower()]

        print(f"After filtering: {len(df)} rows remaining")
        if df.empty:
            error_msg = "No matching records found with the given filters."
            print(f"Error: {error_msg}")
            return jsonify({"detail": error_msg}), 404
        
        # Process emails
        results = []
        for _, row in df.iterrows():
            to_email = row.get("Email")
            contact_person = row.get("Contact Person", "there")
            print(f"Processing email for {contact_person} ({to_email})")
            
            generated_msg = generate_email(row, prompt)
            print(f"Generated message before Calendly link:\n{generated_msg}")
            
            # Add Calendly booking link
            final_message = append_calendly_link(generated_msg, contact_person)
            print(f"Final message with Calendly link:\n{final_message}")
            
            success = send_email(to_email, contact_person, final_message, sender_email, sender_password, attachment, row)
            results.append({
                "email": to_email,
                "contact": contact_person,
                "success": success
            })
            time.sleep(1.5)  # Prevent SMTP rate-limiting
        
        response_msg = f"Processed {len(results)} emails"
        print(f"Success: {response_msg}")
        return jsonify({"message": response_msg, "results": results})
    
    except Exception as e:
        error_msg = f"An error occurred: {str(e)}"
        print(f"Error: {error_msg}")
        traceback.print_exc()
        return jsonify({"detail": error_msg}), 500

# SMS sending function
def send_sms(to_phone, contact_person, generated_message, row=None):
    db = None
    try:
        print(f"Sending SMS to {to_phone}...")
        has_row = row is not None
        company_name = row.get("Name of the Exhibitor", "your company") if has_row else "your company"
        sector_name = row.get("Sector", "your sector") if has_row else "your sector"
        
        # Format phone number (ensure it starts with +)
        if not to_phone.startswith('+'):
            # If it doesn't start with +, assume it's a US number and add +1
            to_phone = '+1' + to_phone.lstrip('1')
        
        print(f"📱 SMS Content: {generated_message}")
        print(f"📱 To: {to_phone}")
        print(f"📱 From: {twilio_phone_number}")
        
        # Send SMS using Twilio
        sms_sent = False
        error_message = None
        message_sid = None
        
        if twilio_client:
            try:
                message = twilio_client.messages.create(
                    body=generated_message,
                    from_=twilio_phone_number,
                    to=to_phone
                )
                message_sid = message.sid
                sms_sent = True
                print(f"✅ SMS sent successfully. Message SID: {message_sid}")
            except Exception as twilio_error:
                error_message = f"Twilio error: {str(twilio_error)}"
                print(f"❌ {error_message}")
                sms_sent = False
        else:
            # Twilio client not initialized - this is an error
            error_message = "Twilio client not initialized. Please check TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN in .env file."
            print(f"❌ {error_message}")
            sms_sent = False
        
        # Save SMS record to database (success or failure)
        db = next(get_db())
        mobile_value = None
        profile_value = None
        
        if has_row:
            # Try different possible column names for mobile
            for mobile_col in ["Mobile", "Mobile Number", "mobile", "Contact No", "Phone"]:
                if mobile_col in row:
                    mobile_value = row[mobile_col]
                    break
                    
            # Try different possible column names for profile
            for profile_col in ["Profile", "Company Profile", "profile", "Description", "About"]:
                if profile_col in row:
                    profile_value = row[profile_col]
                    break
        
        sms_record = SMSRecord(
            recipient_phone=to_phone,
            company_name=company_name,
            contact_person=contact_person,
            mobile_number=mobile_value,
            profile=profile_value,
            sector=sector_name,
            state=row.get("State", None) if has_row else None,
            success=sms_sent,
            error_message=error_message,
            message_content=generated_message
        )
        db.add(sms_record)
        db.commit()
        db.refresh(sms_record)
        
        if sms_sent:
            print(f"✅ SMS record saved to database (ID: {sms_record.id})")
        else:
            print(f"❌ Failed SMS record saved to database (ID: {sms_record.id})")
        
        # Log SMS send (always log, success or failure)
        try:
            send_log_headers = [
                'timestamp', 'recipient_phone', 'company_name', 'contact_person',
                'sector', 'state', 'success', 'error_message', 'sms_record_id'
            ]
            append_csv_row(
                file_path=os.path.join('logs', 'sms_send_log.csv'),
                headers=send_log_headers,
                row_dict={
                    'timestamp': datetime.now().isoformat(),
                    'recipient_phone': to_phone,
                    'company_name': company_name,
                    'contact_person': contact_person,
                    'sector': sector_name,
                    'state': row.get("State", None) if has_row else None,
                    'success': sms_sent,
                    'error_message': error_message,
                    'sms_record_id': sms_record.id,
                }
            )
            print(f"✅ SMS log entry written to CSV")
        except Exception as log_error:
            print(f"⚠️ Failed to write SMS log entry: {log_error}")
            traceback.print_exc()
        
        if not sms_sent:
            raise Exception(error_message or "SMS sending failed")
        
        return True

    except Exception as e:
        error_message = str(e)
        print(f"❌ Failed to send SMS to {contact_person} ({to_phone}): {error_message}")
        traceback.print_exc()
        
        # Save failed SMS record
        sms_record = None
        try:
            if db is None:
                db = next(get_db())
            
            mobile_value = None
            profile_value = None
            
            if has_row:
                for mobile_col in ["Mobile", "Mobile Number", "mobile", "Contact No", "Phone"]:
                    if mobile_col in row:
                        mobile_value = row[mobile_col]
                        break
                        
                for profile_col in ["Profile", "Company Profile", "profile", "Description", "About"]:
                    if profile_col in row:
                        profile_value = row[profile_col]
                        break
                
                state_value = row.get("State", None)
            else:
                state_value = None
            
            # These variables are defined at the start of the function, so they're always available
            company_name_val = company_name
            sector_name_val = sector_name
            generated_message_val = generated_message
            
            sms_record = SMSRecord(
                recipient_phone=to_phone,
                company_name=company_name_val,
                contact_person=contact_person,
                mobile_number=mobile_value,
                profile=profile_value,
                sector=sector_name_val,
                state=state_value,
                success=False,
                error_message=error_message,
                message_content=generated_message_val
            )
            db.add(sms_record)
            db.commit()
            db.refresh(sms_record)
            print(f"✅ Failed SMS record saved to database (ID: {sms_record.id})")
        except Exception as db_error:
            print(f"❌ Failed to save failed SMS record: {db_error}")
            traceback.print_exc()
            if db:
                db.rollback()
        
        # Always log to CSV, even on failure
        try:
            send_log_headers = [
                'timestamp', 'recipient_phone', 'company_name', 'contact_person',
                'sector', 'state', 'success', 'error_message', 'sms_record_id'
            ]
            # These variables are defined at the start of the function, so they're always available
            company_name_log = company_name
            sector_name_log = sector_name
            state_value_log = row.get("State", None) if has_row else None
            
            append_csv_row(
                file_path=os.path.join('logs', 'sms_send_log.csv'),
                headers=send_log_headers,
                row_dict={
                    'timestamp': datetime.now().isoformat(),
                    'recipient_phone': to_phone,
                    'company_name': company_name_log,
                    'contact_person': contact_person,
                    'sector': sector_name_log,
                    'state': state_value_log,
                    'success': False,
                    'error_message': error_message,
                    'sms_record_id': sms_record.id if sms_record and getattr(sms_record, 'id', None) else None,
                }
            )
            print(f"✅ Failed SMS log entry written to CSV")
        except Exception as log_error:
            print(f"⚠️ Failed to write failed SMS log entry: {log_error}")
            traceback.print_exc()
        
        return False
            
    finally:
        if db:
            db.close()

# WhatsApp sending function
def send_whatsapp(to_phone, contact_person, generated_message, row=None):
    db = None
    try:
        print(f"Sending WhatsApp message to {to_phone}...")
        has_row = row is not None
        company_name = row.get("Name of the Exhibitor", "your company") if has_row else "your company"
        sector_name = row.get("Sector", "your sector") if has_row else "your sector"
        
        # Format phone number (ensure it starts with +)
        if not to_phone.startswith('+'):
            # If it doesn't start with +, assume it's a US number and add +1
            to_phone = '+1' + to_phone.lstrip('1')
        
        # Format Twilio phone number for WhatsApp (must be in format whatsapp:+number)
        whatsapp_from = f'whatsapp:{twilio_phone_number}'
        whatsapp_to = f'whatsapp:{to_phone}'
        
        print(f"💬 WhatsApp Content: {generated_message}")
        print(f"💬 To: {whatsapp_to}")
        print(f"💬 From: {whatsapp_from}")
        
        # Send WhatsApp message using Twilio
        if twilio_client:
            try:
                message = twilio_client.messages.create(
                    body=generated_message,
                    from_=whatsapp_from,
                    to=whatsapp_to
                )
                print(f"✅ WhatsApp message sent successfully. Message SID: {message.sid}")
            except Exception as twilio_error:
                error_message = f"Twilio WhatsApp error: {str(twilio_error)}"
                print(f"❌ {error_message}")
                raise Exception(error_message)
        else:
            # Fallback to mock if Twilio client is not initialized
            print("⚠️ Twilio client not initialized, using mock WhatsApp sending")
            time.sleep(0.5)
        
        # Save successful WhatsApp record to database
        db = next(get_db())
        mobile_value = None
        profile_value = None
        
        if has_row:
            # Try different possible column names for mobile
            for mobile_col in ["Mobile", "Mobile Number", "mobile", "Contact No", "Phone"]:
                if mobile_col in row:
                    mobile_value = row[mobile_col]
                    break
                    
            # Try different possible column names for profile
            for profile_col in ["Profile", "Company Profile", "profile", "Description", "About"]:
                if profile_col in row:
                    profile_value = row[profile_col]
                    break
        
        whatsapp_record = WhatsAppRecord(
            recipient_phone=to_phone,
            company_name=company_name,
            contact_person=contact_person,
            mobile_number=mobile_value,
            profile=profile_value,
            sector=sector_name,
            state=row.get("State", None) if has_row else None,
            success=True,
            message_content=generated_message
        )
        db.add(whatsapp_record)
        db.commit()
        db.refresh(whatsapp_record)
        print(f"✅ WhatsApp record saved to database")
        
        # Log WhatsApp send
        try:
            send_log_headers = [
                'timestamp', 'recipient_phone', 'company_name', 'contact_person',
                'sector', 'state', 'success', 'error_message', 'whatsapp_record_id'
            ]
            append_csv_row(
                file_path=os.path.join('logs', 'whatsapp_send_log.csv'),
                headers=send_log_headers,
                row_dict={
                    'timestamp': datetime.now().isoformat(),
                    'recipient_phone': to_phone,
                    'company_name': company_name,
                    'contact_person': contact_person,
                    'sector': sector_name,
                    'state': row.get("State", None) if has_row else None,
                    'success': True,
                    'error_message': None,
                    'whatsapp_record_id': whatsapp_record.id,
                }
            )
        except Exception as _:
            pass
        
        return True

    except Exception as e:
        error_message = str(e)
        print(f"❌ Failed to send WhatsApp message to {contact_person} ({to_phone}): {error_message}")
        traceback.print_exc()
        
        # Save failed WhatsApp record
        try:
            if db is None:
                db = next(get_db())
            
            mobile_value = None
            profile_value = None
            
            if has_row:
                for mobile_col in ["Mobile", "Mobile Number", "mobile", "Contact No", "Phone"]:
                    if mobile_col in row:
                        mobile_value = row[mobile_col]
                        break
                        
                for profile_col in ["Profile", "Company Profile", "profile", "Description", "About"]:
                    if profile_col in row:
                        profile_value = row[profile_col]
                        break
                
                state_value = row.get("State", None)
            else:
                state_value = None
            
            whatsapp_record = WhatsAppRecord(
                recipient_phone=to_phone,
                company_name=company_name if 'company_name' in locals() else None,
                contact_person=contact_person,
                mobile_number=mobile_value,
                profile=profile_value,
                sector=sector_name if 'sector_name' in locals() else None,
                state=state_value,
                success=False,
                error_message=error_message,
                message_content=generated_message if 'generated_message' in locals() else None
            )
            db.add(whatsapp_record)
            db.commit()
            print(f"✅ Failed WhatsApp record saved to database")
        except Exception as db_error:
            print(f"❌ Failed to save failed WhatsApp record: {db_error}")
            traceback.print_exc()
            if db:
                db.rollback()
        finally:
            try:
                send_log_headers = [
                    'timestamp', 'recipient_phone', 'company_name', 'contact_person',
                    'sector', 'state', 'success', 'error_message', 'whatsapp_record_id'
                ]
                append_csv_row(
                    file_path=os.path.join('logs', 'whatsapp_send_log.csv'),
                    headers=send_log_headers,
                    row_dict={
                        'timestamp': datetime.now().isoformat(),
                        'recipient_phone': to_phone,
                'company_name': company_name,
                        'contact_person': contact_person,
                        'sector': sector_name if 'sector_name' in locals() else None,
                        'state': row.get("State", None) if has_row else None,
                        'success': False,
                        'error_message': error_message,
                        'whatsapp_record_id': whatsapp_record.id if 'whatsapp_record' in locals() and getattr(whatsapp_record, 'id', None) else None,
                    }
                )
            except Exception as _:
                pass
        return False
            
    finally:
        if db:
            db.close()

@app.route('/send-sms', methods=['POST'])
def send_sms_batch():
    print(f"Received SMS request with form data: {request.form}")
    
    prompt = request.form.get('prompt', '')
    sector = request.form.get('sector', '')
    state = request.form.get('state', '')
    
    print(f"Parsed parameters: prompt='{prompt}', sector='{sector}', state='{state}'")
    
    # Validate environment variables
    if not groq_api_key:
        error_msg = "Missing GROQ_API_KEY. Please check your .env file."
        print(f"Error: {error_msg}")
        return jsonify({"detail": error_msg}), 500
    
    try:
        # Process the uploaded CSV file or use the default one
        if 'recipients_csv' in request.files and request.files['recipients_csv'].filename:
            file = request.files['recipients_csv']
            print(f"Reading uploaded CSV file: {file.filename}")
            df = pd.read_csv(file, 
                           delimiter=',',
                           quotechar='"',
                           quoting=csv.QUOTE_MINIMAL,
                           encoding='utf-8')
            df = df.dropna(subset=["Mobile"])
            print(f"CSV file loaded with {len(df)} rows after dropna")
        else:
            print("Using default CSV file...")
            df = pd.read_csv("sms_data.csv").dropna(subset=["Mobile", "Profile", "Sector", "State"])
            print(f"Default CSV file loaded with {len(df)} rows")
        
        # Apply filters if provided
        if sector:
            print(f"Filtering by sector: {sector}")
            df = df[df["Sector"].str.lower() == sector.lower()]
        if state:
            print(f"Filtering by state: {state}")
            df = df[df["State"].str.lower() == state.lower()]

        print(f"After filtering: {len(df)} rows remaining")
        if df.empty:
            error_msg = "No matching records found with the given filters."
            print(f"Error: {error_msg}")
            return jsonify({"detail": error_msg}), 404
        
        # Process SMS
        results = []
        for _, row in df.iterrows():
            to_phone = str(row.get("Mobile", "")).strip()
            contact_person = row.get("Contact Person", "there")
            print(f"Processing SMS for {contact_person} ({to_phone})")
            
            generated_msg = generate_sms(row, prompt)
            print(f"Generated SMS message:\n{generated_msg}")
            
            success = send_sms(to_phone, contact_person, generated_msg, row)
            results.append({
                "phone": to_phone,
                "contact": contact_person,
                "success": success
            })
            time.sleep(2)  # 2 second delay between messages as requested
        
        response_msg = f"Processed {len(results)} SMS messages"
        print(f"Success: {response_msg}")
        return jsonify({"message": response_msg, "results": results})
    
    except Exception as e:
        error_msg = f"An error occurred: {str(e)}"
        print(f"Error: {error_msg}")
        traceback.print_exc()
        return jsonify({"detail": error_msg}), 500

@app.route('/send-whatsapp', methods=['POST'])
def send_whatsapp_batch():
    print(f"Received WhatsApp request with form data: {request.form}")
    
    prompt = request.form.get('prompt', '')
    sector = request.form.get('sector', '')
    state = request.form.get('state', '')
    
    print(f"Parsed parameters: prompt='{prompt}', sector='{sector}', state='{state}'")
    
    # Validate environment variables
    if not groq_api_key:
        error_msg = "Missing GROQ_API_KEY. Please check your .env file."
        print(f"Error: {error_msg}")
        return jsonify({"detail": error_msg}), 500
    
    try:
        # Process the uploaded CSV file or use the default one
        if 'recipients_csv' in request.files and request.files['recipients_csv'].filename:
            file = request.files['recipients_csv']
            print(f"Reading uploaded CSV file: {file.filename}")
            df = pd.read_csv(file, 
                           delimiter=',',
                           quotechar='"',
                           quoting=csv.QUOTE_MINIMAL,
                           encoding='utf-8')
            df = df.dropna(subset=["Mobile"])
            print(f"CSV file loaded with {len(df)} rows after dropna")
        else:
            print("Using default CSV file...")
            df = pd.read_csv("whatsapp_data.csv").dropna(subset=["Mobile", "Profile", "Sector", "State"])
            print(f"Default CSV file loaded with {len(df)} rows")
        
        # Apply filters if provided
        if sector:
            print(f"Filtering by sector: {sector}")
            df = df[df["Sector"].str.lower() == sector.lower()]
        if state:
            print(f"Filtering by state: {state}")
            df = df[df["State"].str.lower() == state.lower()]

        print(f"After filtering: {len(df)} rows remaining")
        if df.empty:
            error_msg = "No matching records found with the given filters."
            print(f"Error: {error_msg}")
            return jsonify({"detail": error_msg}), 404
        
        # Process WhatsApp messages
        results = []
        for _, row in df.iterrows():
            to_phone = str(row.get("Mobile", "")).strip()
            contact_person = row.get("Contact Person", "there")
            print(f"Processing WhatsApp message for {contact_person} ({to_phone})")
            
            generated_msg = generate_whatsapp(row, prompt)
            print(f"Generated WhatsApp message:\n{generated_msg}")
            
            success = send_whatsapp(to_phone, contact_person, generated_msg, row)
            results.append({
                "phone": to_phone,
                "contact": contact_person,
                "success": success
            })
            time.sleep(2)  # 2 second delay between messages as requested
        
        response_msg = f"Processed {len(results)} WhatsApp messages"
        print(f"Success: {response_msg}")
        return jsonify({"message": response_msg, "results": results})
    
    except Exception as e:
        error_msg = f"An error occurred: {str(e)}"
        print(f"Error: {error_msg}")
        traceback.print_exc()
        return jsonify({"detail": error_msg}), 500

# Helper function to format datetime in IST
def format_ist_time(dt):
    if dt is None:
        return None
    
    try:
        # Create timezone objects
        utc_tz = pytz.UTC
        ist_tz = pytz.timezone('Asia/Kolkata')
        
        # If datetime is naive, assume it's already in IST
        # (since we store it as naive IST in the database)
        if dt.tzinfo is None:
            dt = ist_tz.localize(dt)
        else:
            # If it has timezone info, convert to IST
            dt = dt.astimezone(ist_tz)
        
        # Format in desired format
        return dt.strftime("%m/%d/%Y, %I:%M:%S %p")
    except Exception as e:
        print(f"Error formatting time: {e}")
        return str(dt)

# 1x1 transparent PNG
PIXEL_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
    b"\x00\x00\x00\x0cIDAT\x78\x9c\x63\x00\x01\x00\x00\x05\x00\x01\x0d\x0a\x2d\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)

@app.route('/track/<token>.png', methods=['GET'])
def track_open(token):
    """Serve a tracking pixel and record the open event."""
    try:
        db: Session = next(get_db())
        tracking = db.query(OpenTracking).filter_by(token=token).first()
        if tracking:
            event = EmailOpenEvent(
                email_record_id=tracking.email_record_id,
                user_agent=request.headers.get('User-Agent'),
                ip_address=request.headers.get('X-Forwarded-For', request.remote_addr)
            )
            db.add(event)
            db.commit()

            # Append email open log 
            try:
                open_log_headers = ['timestamp', 'email_record_id', 'token', 'user_agent', 'ip_address']
                append_csv_row(
                    file_path=os.path.join('logs', 'email_open_log.csv'),
                    headers=open_log_headers,
                    row_dict={
                        'timestamp': datetime.now().isoformat(),
                        'email_record_id': tracking.email_record_id,
                        'token': token,
                        'user_agent': request.headers.get('User-Agent'),
                        'ip_address': request.headers.get('X-Forwarded-For', request.remote_addr),
                    }
                )
            except Exception as _:
                pass
    except Exception:
        # Do not leak errors to pixel consumers
        pass

    resp = make_response(PIXEL_PNG_BYTES)
    resp.headers['Content-Type'] = 'image/png'
    resp.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    resp.headers['Pragma'] = 'no-cache'
    resp.headers['Expires'] = '0'
    return resp

@app.route('/click/<token>', methods=['GET'])
def track_click(token):
    """Record a click event and redirect to the destination URL."""
    try:
        db: Session = next(get_db())
        row = db.query(ClickTracking).filter_by(token=token).first()
        if row:
            event = EmailClickEvent(
                email_record_id=row.email_record_id,
                user_agent=request.headers.get('User-Agent'),
                ip_address=request.headers.get('X-Forwarded-For', request.remote_addr),
                token=token,
            )
            db.add(event)
            db.commit()
            
            # Append click log
            try:
                click_log_headers = ['timestamp', 'email_record_id', 'token', 'destination_url', 'user_agent', 'ip_address']
                append_csv_row(
                    file_path=os.path.join('logs', 'email_click_log.csv'),
                    headers=click_log_headers,
                    row_dict={
                        'timestamp': datetime.now().isoformat(),
                        'email_record_id': row.email_record_id,
                        'token': token,
                        'destination_url': row.destination_url,
                        'user_agent': request.headers.get('User-Agent'),
                        'ip_address': request.headers.get('X-Forwarded-For', request.remote_addr),
                    }
                )
            except Exception:
                pass
            return redirect(row.destination_url)
    except Exception:
        pass
    # Fallback if token missing or error: go to homepage
    return redirect('/')

@app.route('/api/email-records', methods=['GET'])
def get_email_records():
    print("Received request for email records")
    db: Session = next(get_db())
    try:
        # Get query parameters with defaults
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        sector = request.args.get('sector')
        state = request.args.get('state')

        print(f"Query parameters: start_date={start_date}, end_date={end_date}, sector={sector}, state={state}")

        # Build query
        query = db.query(EmailRecord)

        # If no dates provided, get all records
        if not start_date and not end_date:
            print("No date range provided, fetching all records")
        else:
            # Convert dates to naive IST datetime objects to match DB storage
            ist = pytz.timezone('Asia/Kolkata')
            if start_date:
                start_dt = datetime.fromisoformat(start_date)
                start_dt = ist.localize(start_dt.replace(hour=0, minute=0, second=0, microsecond=0))
                start_dt = start_dt.replace(tzinfo=None)
            else:
                start_dt = datetime.min

            if end_date:
                end_dt = datetime.fromisoformat(end_date)
                end_dt = ist.localize(end_dt.replace(hour=23, minute=59, second=59, microsecond=999999))
                end_dt = end_dt.replace(tzinfo=None)
            else:
                end_dt = datetime.max

            query = query.filter(EmailRecord.sent_at >= start_dt, EmailRecord.sent_at <= end_dt)

        if sector:
            query = query.filter(EmailRecord.sector == sector)
        if state:
            query = query.filter(EmailRecord.state == state)

        # Execute query
        records = query.all()
        print(f"Found {len(records)} email records")

        # Convert to list of dictionaries
        result = [
            {
                'id': record.id,
                'recipient_email': record.recipient_email,
                'company_name': record.company_name,
                'contact_person': record.contact_person,
                'mobile_number': record.mobile_number,
                'profile': record.profile,
                'sector': record.sector,
                'state': record.state,
                'sent_at': format_ist_time(record.sent_at),
                'success': record.success,
                'error_message': record.error_message,
                'attachment_name': record.attachment_name,
                'open_count': (db.query(EmailOpenEvent)
                                   .filter(EmailOpenEvent.email_record_id == record.id)
                                   .count()),
                'click_count': (db.query(EmailClickEvent)
                                    .filter(EmailClickEvent.email_record_id == record.id)
                                    .count()),
            }
            for record in records
        ]

        print("DEBUG: Returning email records:", result)
        return jsonify(result)
    except Exception as e:
        print(f"Error getting email records: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()

@app.route('/api/email-records', methods=['POST'])
def create_email_record():
    db: Session = next(get_db())
    try:
        data = request.json
        print("DEBUG: Received data for record creation:", data)
        
        # Create record with current IST time
        current_time = get_current_time_ist()
        print(f"DEBUG: Current UTC time: {datetime.utcnow()}")
        print(f"DEBUG: Current server time: {datetime.now()}")
        print(f"DEBUG: Generated IST time: {current_time}")
        print(f"DEBUG: Formatted IST time: {format_ist_time(current_time)}")
        
        record = EmailRecord(
            recipient_email=data['recipient_email'],
            company_name=data.get('company_name'),
            contact_person=data.get('contact_person'),
            mobile_number=data.get('mobile_number'),
            profile=data.get('profile'),
            sector=data.get('sector'),
            state=data.get('state'),
            success=data.get('success', True),
            error_message=data.get('error_message'),
            attachment_name=data.get('attachment_name'),
            sent_at=current_time
        )
        
        db.add(record)
        db.commit()
        db.refresh(record)
        
        result = {
            'id': record.id,
            'recipient_email': record.recipient_email,
            'company_name': record.company_name,
            'contact_person': record.contact_person,
            'mobile_number': record.mobile_number,
            'profile': record.profile,
            'sector': record.sector,
            'state': record.state,
            'sent_at': format_ist_time(record.sent_at),
            'success': record.success,
            'error_message': record.error_message,
            'attachment_name': record.attachment_name
        }
        return jsonify(result), 201
    except Exception as e:
        db.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()

# Configure APScheduler
app.config['SCHEDULER_API_ENABLED'] = True
app.config['SCHEDULER_JOBSTORES'] = {
    'default': SQLAlchemyJobStore(url='sqlite:///scheduler.db')
}

scheduler = APScheduler()
scheduler.init_app(app)
scheduler.start()

def process_scheduled_email(task_id):
    """Process a scheduled email task"""
    db = next(get_db())
    try:
        task = db.query(ScheduledEmail).filter_by(id=task_id).first()
        if not task:
            print(f"❌ Scheduled task {task_id} not found")
            return
        
        # Parse CSV data from stored JSON
        df = pd.read_json(task.recipient_csv_data)
        
        # Apply filters if provided
        if task.sector:
            df = df[df["Sector"].str.lower() == task.sector.lower()]
        if task.state:
            df = df[df["State"].str.lower() == task.state.lower()]
            
        # Handle attachment if present
        attachment = None
        if task.attachment_path:
            try:
                print(f"Opening attachment: {task.attachment_path}")
                attachment = open(task.attachment_path, 'rb')
                # Create a FileStorage-like object
                class FileStorage:
                    def __init__(self, file, filename):
                        self.file = file
                        self.filename = filename
                    def read(self):
                        return self.file.read()
                    def seek(self, pos):
                        return self.file.seek(pos)
                
                attachment = FileStorage(attachment, os.path.basename(task.attachment_path))
                print(f"✅ Attachment loaded successfully")
            except Exception as e:
                print(f"❌ Error opening attachment: {e}")
                traceback.print_exc()
            
        for _, row in df.iterrows():
            to_email = row.get("Email")
            contact_person = row.get("Contact Person", "there")
            
            # Generate email with custom prompt if provided
            generated_msg = generate_email(row, task.ai_prompt)
            final_message = append_calendly_link(generated_msg, contact_person)
            
            # Send email
            success = send_email(
                to_email, 
                contact_person, 
                final_message, 
                sender_email, 
                sender_password, 
                attachment,
                row
            )
            
            time.sleep(1.5)  # Prevent SMTP rate-limiting
        
        # Update task status
        task.status = 'completed'
        db.commit()
        
    except Exception as e:
        print(f"❌ Error processing scheduled task {task_id}: {e}")
        traceback.print_exc()
        task.status = 'failed'
        db.commit()
    finally:
        # Close attachment if it was opened
        if attachment and hasattr(attachment, 'file'):
            attachment.file.close()
        db.close()

@app.route('/schedule-emails', methods=['POST'])
def schedule_emails():
    """Schedule emails for future sending"""
    try:
        # Get form data
        csv_file = request.files.get('recipients_csv')
        attachment = request.files.get('attachment')
        ai_prompt = request.form.get('ai_prompt', '')
        sector = request.form.get('sector', '')
        state = request.form.get('state', '')
        scheduled_time = request.form.get('scheduled_time')  # Expected in ISO format
        
        if not csv_file or not scheduled_time:
            return jsonify({'error': 'Missing required fields'}), 400
            
        # Read and validate CSV
        df = pd.read_csv(csv_file)
        if 'Email' not in df.columns:
            return jsonify({'error': 'CSV must contain an Email column'}), 400
            
        # Save attachment if provided
        attachment_path = None
        if attachment:
            attachment_path = os.path.join('uploads', attachment.filename)
            os.makedirs('uploads', exist_ok=True)
            attachment.save(attachment_path)
        
        # Parse the scheduled time
        try:
            # Remove 'Z' and handle timezone
            if scheduled_time.endswith('Z'):
                scheduled_time = scheduled_time[:-1]  # Remove 'Z'
                dt = datetime.fromisoformat(scheduled_time)
                dt = dt.replace(tzinfo=pytz.UTC)  # Set as UTC
            else:
                dt = datetime.fromisoformat(scheduled_time)
                if dt.tzinfo is None:
                    dt = pytz.UTC.localize(dt)
        except ValueError as e:
            return jsonify({'error': f'Invalid date format: {str(e)}'}), 400
        
        # Create scheduled task record
        db = next(get_db())
        scheduled_task = ScheduledEmail(
            scheduled_time=dt,
            recipient_csv_data=df.to_json(),
            ai_prompt=ai_prompt,
            sector=sector,
            state=state,
            attachment_path=attachment_path,
            status='pending'
        )
        db.add(scheduled_task)
        db.commit()
        
        # Schedule the job
        scheduler.add_job(
            func=process_scheduled_email,
            trigger='date',
            run_date=dt,
            args=[scheduled_task.id],
            id=f'email_task_{scheduled_task.id}'
        )
        
        return jsonify({
            'message': 'Email task scheduled successfully',
            'task_id': scheduled_task.id,
            'scheduled_time': dt.isoformat()
        })
        
    except Exception as e:
        print(f"❌ Error scheduling emails: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/sms-records', methods=['GET'])
def get_sms_records():
    print("Received request for SMS records")
    db: Session = next(get_db())
    try:
        # Get query parameters with defaults
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        sector = request.args.get('sector')
        state = request.args.get('state')

        print(f"Query parameters: start_date={start_date}, end_date={end_date}, sector={sector}, state={state}")

        # Build query
        query = db.query(SMSRecord)

        # If no dates provided, get all records
        if not start_date and not end_date:
            print("No date range provided, fetching all SMS records")
        else:
            # Convert dates to naive IST datetime objects to match DB storage
            ist = pytz.timezone('Asia/Kolkata')
            if start_date:
                start_dt = datetime.fromisoformat(start_date)
                start_dt = ist.localize(start_dt.replace(hour=0, minute=0, second=0, microsecond=0))
                start_dt = start_dt.replace(tzinfo=None)
            else:
                start_dt = datetime.min

            if end_date:
                end_dt = datetime.fromisoformat(end_date)
                end_dt = ist.localize(end_dt.replace(hour=23, minute=59, second=59, microsecond=999999))
                end_dt = end_dt.replace(tzinfo=None)
            else:
                end_dt = datetime.max

            query = query.filter(SMSRecord.sent_at >= start_dt, SMSRecord.sent_at <= end_dt)

        if sector:
            query = query.filter(SMSRecord.sector == sector)
        if state:
            query = query.filter(SMSRecord.state == state)

        # Execute query
        records = query.all()
        print(f"Found {len(records)} SMS records")

        # Convert to list of dictionaries
        result = [
            {
                'id': record.id,
                'recipient_phone': record.recipient_phone,
                'company_name': record.company_name,
                'contact_person': record.contact_person,
                'mobile_number': record.mobile_number,
                'profile': record.profile,
                'sector': record.sector,
                'state': record.state,
                'sent_at': format_ist_time(record.sent_at),
                'success': record.success,
                'error_message': record.error_message,
                'message_content': record.message_content,
            }
            for record in records
        ]

        print("DEBUG: Returning SMS records:", result)
        return jsonify(result)
    except Exception as e:
        print(f"Error getting SMS records: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()

@app.route('/api/whatsapp-records', methods=['GET'])
def get_whatsapp_records():
    print("Received request for WhatsApp records")
    db: Session = next(get_db())
    try:
        # Get query parameters with defaults
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        sector = request.args.get('sector')
        state = request.args.get('state')

        print(f"Query parameters: start_date={start_date}, end_date={end_date}, sector={sector}, state={state}")

        # Build query
        query = db.query(WhatsAppRecord)

        # If no dates provided, get all records
        if not start_date and not end_date:
            print("No date range provided, fetching all WhatsApp records")
        else:
            # Convert dates to naive IST datetime objects to match DB storage
            ist = pytz.timezone('Asia/Kolkata')
            if start_date:
                start_dt = datetime.fromisoformat(start_date)
                start_dt = ist.localize(start_dt.replace(hour=0, minute=0, second=0, microsecond=0))
                start_dt = start_dt.replace(tzinfo=None)
            else:
                start_dt = datetime.min

            if end_date:
                end_dt = datetime.fromisoformat(end_date)
                end_dt = ist.localize(end_dt.replace(hour=23, minute=59, second=59, microsecond=999999))
                end_dt = end_dt.replace(tzinfo=None)
            else:
                end_dt = datetime.max

            query = query.filter(WhatsAppRecord.sent_at >= start_dt, WhatsAppRecord.sent_at <= end_dt)

        if sector:
            query = query.filter(WhatsAppRecord.sector == sector)
        if state:
            query = query.filter(WhatsAppRecord.state == state)

        # Execute query
        records = query.all()
        print(f"Found {len(records)} WhatsApp records")

        # Convert to list of dictionaries
        result = [
            {
                'id': record.id,
                'recipient_phone': record.recipient_phone,
                'company_name': record.company_name,
                'contact_person': record.contact_person,
                'mobile_number': record.mobile_number,
                'profile': record.profile,
                'sector': record.sector,
                'state': record.state,
                'sent_at': format_ist_time(record.sent_at),
                'success': record.success,
                'error_message': record.error_message,
                'message_content': record.message_content,
            }
            for record in records
        ]

        print("DEBUG: Returning WhatsApp records:", result)
        return jsonify(result)
    except Exception as e:
        print(f"Error getting WhatsApp records: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()

@app.route('/scheduled-tasks', methods=['GET'])
def get_scheduled_tasks():
    """Get list of scheduled email tasks"""
    try:
        db = next(get_db())
        tasks = db.query(ScheduledEmail).all()
        return jsonify([task.to_dict() for task in tasks])
    except Exception as e:
        print(f"❌ Error fetching scheduled tasks: {e}")
        return jsonify({'error': str(e)}), 500

print("Flask API setup complete, starting server...")
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True) 