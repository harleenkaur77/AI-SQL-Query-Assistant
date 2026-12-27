import os
import requests
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).resolve().parent / ".env")


def send_otp_email(receiver_email, otp):

    api_key = os.getenv("BREVO_API_KEY")
    sender_email = os.getenv("MAIL_FROM")

    if not api_key or not sender_email:
        print("Brevo configuration missing.")
        return False

    url = "https://api.brevo.com/v3/smtp/email"

    headers = {
        "accept": "application/json",
        "api-key": api_key,
        "content-type": "application/json"
    }

    payload = {
        "sender": {
            "name": "AI SQL Query Assistant",
            "email": sender_email
        },
        "to": [
            {
                "email": receiver_email
            }
        ],
        "subject": "Password Reset OTP",
        "htmlContent": f"""
        <html>
        <body style="font-family: Arial;">

            <h2>Password Reset Request</h2>

            <p>Your AI SQL Query Assistant OTP is:</p>

            <h1 style="color: #2563eb; letter-spacing: 5px;">
                {otp}
            </h1>

            <p>This OTP is valid for 5 minutes.</p>

            <p>If you did not request this, ignore this email.</p>

            <br>

            <p>AI SQL Query Assistant Team</p>

        </body>
        </html>
        """
    }

    try:

        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=15
        )

        if response.status_code in (200, 201, 202):
            return True

        print("Brevo Error:", response.status_code, response.text)
        return False

    except requests.RequestException as error:

        print("Email sending failed:", str(error))
        return False