import os
import json
import requests
from datetime import datetime, timedelta
from msal import ConfidentialClientApplication
import logging

class EmailService:
    def __init__(self):
        self.client_id = os.environ.get('CLIENT_ID')
        self.client_secret = os.environ.get('CLIENT_SECRET')
        self.tenant_id = os.environ.get('TENANT_ID')
        self.send_emails = os.environ.get('SEND_EMAILS', 'false').lower() == 'true'
        
        # Initialize MSAL app
        self.app = ConfidentialClientApplication(
            client_id=self.client_id,
            client_credential=self.client_secret,
            authority=f"https://login.microsoftonline.com/{self.tenant_id}"
        )
        
        self.access_token = None
        self.token_expires = None
        
    def get_access_token(self):
        """Get access token for Microsoft Graph API"""
        try:
            # Check if token is still valid
            if self.access_token and self.token_expires and datetime.now() < self.token_expires:
                return self.access_token
            
            # Get new token using client credentials flow
            scopes = ["https://graph.microsoft.com/.default"]
            result = self.app.acquire_token_for_client(scopes=scopes)
            
            if "access_token" in result:
                self.access_token = result["access_token"]
                # Set expiration time (subtract 5 minutes for safety)
                expires_in = result.get("expires_in", 3600)
                self.token_expires = datetime.now() + timedelta(seconds=expires_in - 300)
                logging.info("Successfully acquired access token")
                return self.access_token
            else:
                error_msg = f"Failed to acquire token: {result.get('error_description', 'Unknown error')}"
                logging.error(error_msg)
                print(f"DEBUG: {error_msg}")
                return None
                
        except Exception as e:
            error_msg = f"Error getting access token: {str(e)}"
            logging.error(error_msg)
            print(f"DEBUG: {error_msg}")
            return None
    
    def send_email(self, to_email, subject, body, reply_to_message_id=None):
        """Send an email using Microsoft Graph API"""
        try:
            if not self.send_emails:
                logging.info(f"Email sending disabled. Would send to {to_email}: {subject}")
                return "mock-message-id-12345"
            
            access_token = self.get_access_token()
            if not access_token:
                logging.error("Failed to get access token")
                return None
            
            # Prepare email data
            email_data = {
                "message": {
                    "subject": subject,
                    "body": {
                        "contentType": "HTML",
                        "content": body
                    },
                    "toRecipients": [
                        {
                            "emailAddress": {
                                "address": to_email
                            }
                        }
                    ]
                }
            }
            
            # Add reply headers if replying to existing message
            if reply_to_message_id:
                email_data["message"]["internetMessageHeaders"] = [
                    {"name": "In-Reply-To", "value": reply_to_message_id},
                    {"name": "References", "value": reply_to_message_id}
                ]
            
            # Send email
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            }
            
            # Pick the sender mailbox UPN (store it in Function App config as SENDER_EMAIL)
            sender = os.environ.get("SENDER_EMAIL", "dmckenney@wisniacapital.com")
            url = f"https://graph.microsoft.com/v1.0/users/{sender}/sendMail"

            response = requests.post(url, headers=headers, json=email_data)

            logging.info(f"Graph API response: {response.status_code} - {response.text}")

            if response.status_code == 202:
                return "sent"
            else:
                return None
        
        except Exception as e:
            logging.error(f"Error sending email: {str(e)}")
            return None
    
    def get_sent_message_id(self, to_email, subject):
        """Get the message ID of a recently sent email"""
        try:
            access_token = self.get_access_token()
            if not access_token:
                return None
            
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            }
            
            # Search for the sent message
            url = f"https://graph.microsoft.com/v1.0/me/mailFolders/sentItems/messages"
            params = {
                "$filter": f"toRecipients/any(r:r/emailAddress/address eq '{to_email}') and subject eq '{subject}'",
                "$orderby": "sentDateTime desc",
                "$top": 1
            }
            
            response = requests.get(url, headers=headers, params=params)
            
            if response.status_code == 200:
                messages = response.json().get('value', [])
                if messages:
                    return messages[0]['id']
            
            return None
            
        except Exception as e:
            logging.error(f"Error getting sent message ID: {str(e)}")
            return None
    
    def has_reply(self, follow_up_item):
        """Check if there's a reply to the original email"""
        try:
            access_token = self.get_access_token()
            if not access_token:
                return False
            
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            }
            
            # Get the original message
            message_id = follow_up_item.get('message_id')
            if not message_id:
                return False
            
            url = f"https://graph.microsoft.com/v1.0/me/messages/{message_id}"
            response = requests.get(url, headers=headers)
            
            if response.status_code == 200:
                message = response.json()
                
                # Check if there are replies
                replies_url = f"https://graph.microsoft.com/v1.0/me/messages/{message_id}/replies"
                replies_response = requests.get(replies_url, headers=headers)
                
                if replies_response.status_code == 200:
                    replies = replies_response.json().get('value', [])
                    return len(replies) > 0
            
            return False
            
        except Exception as e:
            logging.error(f"Error checking for replies: {str(e)}")
            return False
    
    def get_email_templates(self):
        """Get email templates for different stages"""
        return {
            "initial": {
                "subject": "Quick question about your business",
                "body": """
                <p>Hi there,</p>
                <p>I hope this email finds you well. I have a quick question about your business that I think could be valuable for you.</p>
                <p>Would you be available for a brief 5-minute call this week?</p>
                <p>Best regards,<br>Your Name</p>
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
