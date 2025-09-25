import smtplib
from email.mime.text import MIMEText

from core.config import get_config

class EmailConfig:
    # Class-level configuration
    SMTP_SERVER = "smtp.gmail.com"
    SMTP_PORT = 587
    SMTP_USER = "maz.dev.team@gmail.com"
    SMTP_PASSWORD = "lakf acgr mkzf dtvz"
    SENDER_EMAIL = "maz.dev.team@gmail.com"



    @staticmethod
    def send_email(destination: str, body: str, subject: str = "No Subject"):
        """
        Sends an email to the specified destination with the provided body and subject.
        """
        # Create a MIMEText object to represent the email
        message = MIMEText(body, "html")
        message["Subject"] = subject
        message["From"] = EmailConfig.SENDER_EMAIL
        message["To"] = destination
        
        try:
            with smtplib.SMTP(EmailConfig.SMTP_SERVER, EmailConfig.SMTP_PORT) as server:
                server.starttls()  # Secure the connection
                server.login(EmailConfig.SMTP_USER, EmailConfig.SMTP_PASSWORD)
                server.sendmail(EmailConfig.SENDER_EMAIL, destination, message.as_string())
                print(f"Email successfully sent to {destination}")
        except Exception as e:
            print(f"Error sending email: {e}")
