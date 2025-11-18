import os
import time
import argparse
import pandas as pd
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from langchain_groq import ChatGroq
from langchain.schema import HumanMessage, SystemMessage
from email.mime.base import MIMEBase
from email import encoders
from dotenv import load_dotenv
from flask import Flask, request, jsonify
from pathlib import Path

# -------------------------------------------------------------------------
# Setup and Environment
# -------------------------------------------------------------------------
load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")
sender_email = os.getenv("ZOHO_EMAIL") or os.getenv("SENDER_EMAIL")
sender_password = os.getenv("ZOHO_APP_PASSWORD") or os.getenv("SENDER_PASSWORD")

# -------------------------------------------------------------------------
# Email Template
# -------------------------------------------------------------------------
TEMPLATE_PATH = "email_template_prompt.txt"
if os.path.exists(TEMPLATE_PATH):
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        template = f.read()
else:
    template = (
        "Hi {contact_person},\n\n"
        "I wanted to reach out about how Scalixity could help {company_name} scale faster in {sector}. "
        "Here’s a bit about your company: {profile}.\n\n"
        "Best regards,\nScalixity Team"
    )

# -------------------------------------------------------------------------
# AI Email Generation
# -------------------------------------------------------------------------
def get_chat():
    if not groq_api_key:
        raise RuntimeError("GROQ_API_KEY not set in environment")
    return ChatGroq(api_key=groq_api_key, model_name="llama-3.1-8b-instant")

def generate_email(row, chat=None):
    try:
        prompt = template.format(
            company_name=row.get("Name of the Exhibitor", "your company"),
            contact_person=row.get("Contact Person", "there"),
            sector=row.get("Sector", "your industry"),
            profile=row.get("Profile", "your company profile")
        )

        if chat is None:
            if not groq_api_key:
                contact_person = row.get("Contact Person", "there")
                company_name = row.get("Name of the Exhibitor", "your company")
                sector = row.get("Sector", "your industry")
                return (
                    f"Hi {contact_person},\n\n"
                    f"I wanted to reach out about how Scalixity could help {company_name} scale faster in {sector}. "
                    f"We specialize in DevOps, cloud, and automation.\n\nBest regards,\nScalixity Team"
                )
            chat = get_chat()

        response = chat.invoke([
            SystemMessage(content="You are an expert business email writer."),
            HumanMessage(content=prompt)
        ])
        return response.content.strip()
    except Exception as e:
        print(f"❌ AI error for {row.get('Contact Person', 'Unknown')}: {e}")
        return "Hi, I wanted to reach out regarding a potential collaboration opportunity."

# -------------------------------------------------------------------------
# Calendly Link
# -------------------------------------------------------------------------
def append_calendly_link(message_body, contact_person):
    calendly_link = "https://calendly.com/scalixitydevops/meet"
    return (
        message_body.strip()
        + f"\n\nIf you're interested in scheduling a meeting, please use this link: {calendly_link}\n\n"
        + f"Looking forward to connecting, {contact_person}!"
    )

# -------------------------------------------------------------------------
# Helper function to get all files from a directory or file path
# -------------------------------------------------------------------------
def get_attachment_files(attachment_path):
    """
    Get list of file paths from attachment_path.
    If it's a directory, return all files in it.
    If it's a file, return a list with that file.
    If it's a list, return as is.
    """
    if attachment_path is None:
        return []
    
    # If it's already a list, return it
    if isinstance(attachment_path, list):
        return [Path(f) for f in attachment_path if os.path.exists(f)]
    
    path = Path(attachment_path)
    
    # If it's a directory, get all files
    if path.is_dir():
        files = [f for f in path.iterdir() if f.is_file()]
        print(f"📁 Found {len(files)} files in directory: {attachment_path}")
        return files
    
    # If it's a file, return it as a list
    if path.is_file():
        print(f"📄 Found file: {attachment_path}")
        return [path]
    
    print(f"⚠️ Warning: Attachment path not found: {attachment_path}")
    return []

# -------------------------------------------------------------------------
# Helper function to get MIME type from file extension
# -------------------------------------------------------------------------
def get_mime_type(file_path):
    """Get MIME type based on file extension"""
    ext = file_path.suffix.lower()
    mime_types = {
        '.pdf': 'application/pdf',
        '.doc': 'application/msword',
        '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        '.xls': 'application/vnd.ms-excel',
        '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
        '.gif': 'image/gif',
        '.txt': 'text/plain',
        '.csv': 'text/csv',
        '.zip': 'application/zip',
        '.rar': 'application/x-rar-compressed',
    }
    return mime_types.get(ext, 'application/octet-stream')

# -------------------------------------------------------------------------
# Email Sending with Zoho (TLS)
# -------------------------------------------------------------------------
def send_emails_tls(recipients, attachment_path=None):
    """
    Send emails with attachments.
    attachment_path can be:
    - A directory path: all files in the directory will be attached
    - A file path: that single file will be attached
    - A list of file paths: all those files will be attached
    - None: no attachments
    """
    smtp_server = os.getenv("SMTP_SERVER", "smtp.zoho.in")
    smtp_port = int(os.getenv("SMTP_PORT", 587))  # ✅ TLS port (works best on Windows)

    # Get all attachment files
    attachment_files = get_attachment_files(attachment_path)
    
    print("🔌 Connecting to Zoho SMTP (TLS)...")
    with smtplib.SMTP(smtp_server, smtp_port, timeout=30) as server:
        server.starttls()  # ✅ enable encryption
        server.login(sender_email, sender_password)
        print("✅ SMTP login successful")

        for row in recipients:
            to_email = row.get("Email")
            contact_person = row.get("Contact Person", "there")
            company_name = row.get("Name of the Exhibitor", "your company")
            sector = row.get("Sector", "your sector")

            subject = f"Scalixity can help {company_name} scale faster in {sector}"

            msg = MIMEMultipart()
            msg["From"] = sender_email
            msg["To"] = to_email
            msg["Subject"] = subject

            body = row["final_message"]
            msg.attach(MIMEText(body, "plain"))

            # Attach all files
            for file_path in attachment_files:
                try:
                    with open(file_path, 'rb') as f:
                        file_content = f.read()
                    
                    filename = file_path.name
                    content_type = get_mime_type(file_path)
                    main_type, sub_type = content_type.split('/', 1)
                    
                    part = MIMEBase(main_type, sub_type)
                    part.set_payload(file_content)
                    encoders.encode_base64(part)
                    part.add_header("Content-Disposition", f'attachment; filename="{filename}"')
                    msg.attach(part)
                    print(f"  📎 Attached: {filename}")
                except Exception as e:
                    print(f"  ⚠️ Failed to attach {file_path}: {e}")

            try:
                server.sendmail(sender_email, to_email, msg.as_string())
                print(f"✅ Sent to {contact_person} ({to_email})")
            except Exception as e:
                print(f"❌ Failed to send to {to_email}: {e}")
            time.sleep(2)  # small delay to prevent throttling

# -------------------------------------------------------------------------
# Campaign Logic
# -------------------------------------------------------------------------
def run_campaign(sector_filter=None, state_filter=None, dry_run=True, limit=None, attachment_path=None):
    """
    Run email campaign.
    attachment_path can be a directory path, file path, or list of file paths.
    All files will be attached to each email.
    """
    df = pd.read_csv("email_data.csv").dropna(subset=["Email", "Profile", "Sector", "State"])

    if sector_filter:
        df = df[df["Sector"].str.lower() == sector_filter.lower()]
    if state_filter:
        df = df[df["State"].str.lower() == state_filter.lower()]
    if df.empty:
        return {"ok": False, "message": "No matching records"}

    chat = None if dry_run else get_chat()
    results = []

    rows_to_send = []
    for _, row in df.iterrows():
        to_email = row.get("Email")
        contact_person = row.get("Contact Person", "there")
        email_text = generate_email(row, chat=chat)
        final_message = append_calendly_link(email_text, contact_person)
        row["final_message"] = final_message
        results.append({"to": to_email, "preview": email_text[:250]})
        rows_to_send.append(row)
        if limit and len(rows_to_send) >= limit:
            break

    if not dry_run:
        send_emails_tls(rows_to_send, attachment_path=attachment_path)

    return {"ok": True, "count": len(rows_to_send), "details": results}

# -------------------------------------------------------------------------
# Flask API (optional)
# -------------------------------------------------------------------------
app = Flask(__name__)

@app.route("/send", methods=["GET"])
def send_route():
    sector = request.args.get("sector")
    state = request.args.get("state")
    dry = request.args.get("dry", "true").lower() == "true"
    limit = request.args.get("limit")
    limit = int(limit) if limit and limit.isdigit() else None
    attachment_path = request.args.get("attachment_path")  # Can be directory or file path
    try:
        res = run_campaign(sector_filter=sector, state_filter=state, dry_run=dry, limit=limit, attachment_path=attachment_path)
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500
    return jsonify(res)

# -------------------------------------------------------------------------
# CLI Runner
# -------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--serve", action="store_true")
    parser.add_argument("--sector")
    parser.add_argument("--state")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--attachment-path", help="Path to directory or file(s) to attach. If directory, all files will be attached.")
    args = parser.parse_args()

    if args.serve:
        app.run(host="127.0.0.1", port=5000, debug=False)
    else:
        dry_mode = args.dry_run or not all([groq_api_key, sender_email, sender_password])
        # Default to 'uploads' directory if it exists and no attachment path specified
        attachment_path = args.attachment_path
        if not attachment_path and os.path.exists("uploads") and os.path.isdir("uploads"):
            attachment_path = "uploads"
            print(f"📁 Using default attachment directory: {attachment_path}")
        result = run_campaign(sector_filter=args.sector, state_filter=args.state, dry_run=dry_mode, limit=args.limit, attachment_path=attachment_path)
        print(result)
