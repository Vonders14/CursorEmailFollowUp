import os
import logging
import requests
from typing import Dict, List
from msal import ConfidentialClientApplication
from datetime import datetime, timedelta


class EmailService:
    """
    Service for sending emails and checking replies using Microsoft Graph API
    """

    def __init__(self):
        self.client_id = os.environ.get("CLIENT_ID")
        self.client_secret = os.environ.get("CLIENT_SECRET")
        self.tenant_id = os.environ.get("TENANT_ID")
        self.send_emails = os.environ.get("SEND_EMAILS", "false").lower() == "true"

        if not all([self.client_id, self.client_secret, self.tenant_id]):
            raise ValueError(
                "Missing required environment variables: CLIENT_ID, CLIENT_SECRET, TENANT_ID"
            )

        # Initialize MSAL app
        self.app = ConfidentialClientApplication(
            client_id=self.client_id,
            client_credential=self.client_secret,
            authority=f"https://login.microsoftonline.com/{self.tenant_id}",
        )

        self._access_token = None
        self._token_expiry = None

    # --------------------------
    # Authentication
    # --------------------------
    def get_access_token(self) -> str:
        """Acquire an access token for Graph API"""
        if self._access_token and self._token_expiry and datetime.utcnow() < self._token_expiry:
            return self._access_token

        scopes = ["https://graph.microsoft.com/.default"]
        result = self.app.acquire_token_silent(scopes, account=None)

        if not result:
            result = self.app.acquire_token_for_client(scopes=scopes)

        if "access_token" in result:
            self._access_token = result["access_token"]
            self._token_expiry = datetime.utcnow() + timedelta(seconds=result.get("expires_in", 3600) - 300)
            return self._access_token

        raise Exception(f"Error acquiring token: {result.get('error_description', 'Unknown error')}")

    # --------------------------
    # Send Email
    # --------------------------
    def send_email(self, to_email: str, subject: str, body: str, reply_to_message_id: str = None) -> Dict:
        """Send email using Graph API and return message identifiers"""
        if not self.send_emails:
            logging.info(f"Email sending disabled. Would send to {to_email}: {subject}")
            return {"id": "mock-id", "internetMessageId": "mock-internet-id"}

        sender_email = os.environ.get("SENDER_EMAIL", "dmckenney@wisniacapital.com")
        url = f"https://graph.microsoft.com/v1.0/users/{sender_email}/sendMail"

        payload = {
            "message": {
                "subject": subject,
                "body": {"contentType": "HTML", "content": body},
                "toRecipients": [{"emailAddress": {"address": to_email}}],
            }
        }

        if reply_to_message_id:
            payload["message"]["internetMessageHeaders"] = [
                {"name": "In-Reply-To", "value": reply_to_message_id},
                {"name": "References", "value": reply_to_message_id},
            ]

        headers = {"Authorization": f"Bearer {self.get_access_token()}", "Content-Type": "application/json"}

        response = requests.post(url, json=payload, headers=headers)
        logging.info(f"Graph API sendMail response: {response.status_code} - {response.text}")

        if response.status_code == 202:
            # Look up the actual message in Sent Items
            message = self.get_sent_message(to_email, subject)
            if message:
                return {"id": message.get("id"), "internetMessageId": message.get("internetMessageId")}
            else:
                logging.warning("Email sent but could not fetch message from Sent Items")
                return {"id": None, "internetMessageId": None}

        raise Exception(f"Failed to send email: {response.status_code} - {response.text}")

    # --------------------------
    # Get Sent Message
    # --------------------------
    def get_sent_message(self, to: str, subject: str) -> Dict:
        """Get message details from Sent Items"""
        try:
            sender_email = os.environ.get("SENDER_EMAIL", "dmckenney@wisniacapital.com")
            url = f"https://graph.microsoft.com/v1.0/users/{sender_email}/mailFolders/sentItems/messages"

            params = {
                "$filter": f"toRecipients/any(r:r/emailAddress/address eq '{to}') and subject eq '{subject}'",
                "$orderby": "sentDateTime desc",
                "$top": 1,
            }

            headers = {"Authorization": f"Bearer {self.get_access_token()}"}
            response = requests.get(url, params=params, headers=headers)

            if response.status_code == 200:
                items = response.json().get("value", [])
                if items:
                    return items[0]

            return None

        except Exception as e:
            logging.warning(f"Could not get sent message: {str(e)}")
            return None

    # --------------------------
    # Check for Replies
    # --------------------------
    def has_reply(self, item: Dict) -> bool:
        """Check if there's a reply to the given email"""
        try:
            sender_email = os.environ.get("SENDER_EMAIL", "dmckenney@wisniacapital.com")
            message_id = item.get("id")

            if not message_id:
                logging.warning("No message ID found, cannot check replies")
                return False

            url = f"https://graph.microsoft.com/v1.0/users/{sender_email}/messages/{message_id}/replies"
            headers = {"Authorization": f"Bearer {self.get_access_token()}"}

            response = requests.get(url, headers=headers)

            if response.status_code == 200:
                replies = response.json().get("value", [])
                return len(replies) > 0
            else:
                logging.warning(f"Reply check failed: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            logging.error(f"Error checking replies: {str(e)}")
            return False


    
    def get_email_templates(self):
        """Get email templates for different stages"""
        return {
            "initial": {
                "subject": "Partnership Opportunity - Quick Question",
                "body": """
                <p>Hello,</p>
                <p>I hope you're doing well. I came across your company and I'm impressed by your work.</p>
                <p>I have a potential partnership opportunity that could benefit both our businesses. Would you be interested in a brief 10-minute call to discuss?</p>
                <p>Looking forward to hearing from you,<br>Devon McKenney</p>
                """
            },
            "follow_up_1": {
                "subject": "Re: Quick question about your business",
                "body": """
                <p>Hi there,</p>
                <p>I wanted to follow up on my previous email about your business.</p>
                <p>I understand you're busy, but I believe this could be really valuable for you. Would you be open to a quick 5-minute call?</p>
                <p>Best regards,<br>Your Name</p>
                """
            },
            "follow_up_2": {
                "subject": "Re: Quick question about your business",
                "body": """
                <p>Hi there,</p>
                <p>I know you're probably swamped, but I wanted to reach out one more time about your business.</p>
                <p>This is my final follow-up. If you're not interested, no worries at all. Just let me know and I'll remove you from my list.</p>
                <p>Best regards,<br>Your Name</p>
                """
            }
        }
