import smtplib

your_email = __import__("os").environ["SMTP_USER"]
app_password = __import__("os").environ["SMTP_APP_PASSWORD"]

try:
    server = smtplib.SMTP("smtp.zoho.in", 587)
    server.starttls()
    server.login(your_email, app_password)
    print("✅ SMTP login successful!")
    server.quit()
except smtplib.SMTPAuthenticationError as e:
    print(f"❌ Authentication failed: {e}")
