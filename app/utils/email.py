import smtplib

from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from app.config import settings


def send_email(
    recipient: str,
    subject: str,
    body: str,
):

    message = MIMEMultipart()

    message["From"] = settings.SMTP_FROM_EMAIL
    message["To"] = recipient
    message["Subject"] = subject

    message.attach(
        MIMEText(body, "html")
    )

    server = smtplib.SMTP(
        settings.SMTP_HOST,
        settings.SMTP_PORT,
    )

    server.starttls()

    server.login(
        settings.SMTP_USERNAME,
        settings.SMTP_PASSWORD,
    )

    server.sendmail(
        settings.SMTP_FROM_EMAIL,
        recipient,
        message.as_string(),
    )

    server.quit()


def send_welcome_email(
    email: str,
    full_name: str,
):

    body = f"""
    <h2>Welcome {full_name}</h2>

    <p>
    Your account has been created successfully.
    </p>
    """

    send_email(
        email,
        "Welcome",
        body,
    )


def send_reset_password_email(
    email: str,
    token: str,
):

    link = f"http://localhost:8000/reset-password?token={token}"

    body = f"""
    <h3>Password Reset</h3>

    <p>
    Click below
    </p>

    <a href="{link}">
        Reset Password
    </a>
    """

    send_email(
        email,
        "Reset Password",
        body,
    )