import azure.functions as func
import json
import logging
from datetime import datetime, timedelta
from services.email_service import EmailService
from services.storage_service import StorageService

def main(req: func.HttpRequest) -> func.HttpResponse:
    """
    Send initial emails to a list of recipients and log them for follow-up
    """
    try:
        # Parse request body
        req_body = req.get_json()
        if not req_body:
            return func.HttpResponse(
                json.dumps({"error": "Request body is required"}),
                status_code=400,
                mimetype="application/json"
            )
        
        emails = req_body.get('emails', [])
        if not emails:
            return func.HttpResponse(
                json.dumps({"error": "No emails provided"}),
                status_code=400,
                mimetype="application/json"
            )
        
        # Initialize services
        email_service = EmailService()
        storage_service = StorageService()
        
        # Get email templates
        templates = email_service.get_email_templates()
        initial_template = templates['initial']
        
        results = []
        
        for email in emails:
            try:
                # Send initial email
                message_id = email_service.send_email(
                    to_email=email,
                    subject=initial_template['subject'],
                    body=initial_template['body']
                )
                
                if message_id:
                    # Create follow-up item
                    follow_up_due_date = (datetime.utcnow() + timedelta(days=2)).isoformat()
                    
                    queue_item = {
                        'to_email': email,
                        'subject': initial_template['subject'],
                        'body': initial_template['body'],
                        'follow_up_due_date': follow_up_due_date,
                        'message_id': message_id,
                        'notes': 'Initial email sent'
                    }
                    
                    # Save to storage table
                    item_id = storage_service.create_follow_up_item(queue_item)
                    
                    if item_id:
                        results.append({
                            'email': email,
                            'status': 'success',
                            'message_id': message_id,
                            'follow_up_id': item_id,
                            'follow_up_due': follow_up_due_date
                        })
                        logging.info(f"Initial email sent to {email}, follow-up scheduled for {follow_up_due_date}")
                    else:
                        results.append({
                            'email': email,
                            'status': 'error',
                            'error': 'Failed to create follow-up item'
                        })
                else:
                    # Get more detailed error information
                    error_details = "Failed to send email - check logs for details"
                    results.append({
                        'email': email,
                        'status': 'error',
                        'error': error_details
                    })
                    logging.error(f"Failed to send email to {email}: {error_details}")
                    
            except Exception as e:
                logging.error(f"Error processing email {email}: {str(e)}")
                results.append({
                    'email': email,
                    'status': 'error',
                    'error': str(e)
                })
        
        # Return results
        return func.HttpResponse(
            json.dumps({
                'message': 'Initial emails processed',
                'results': results,
                'total_emails': len(emails),
                'successful': len([r for r in results if r['status'] == 'success'])
            }),
            status_code=200,
            mimetype="application/json"
        )
        
    except Exception as e:
        logging.error(f"Error in send_initial_emails: {str(e)}")
        return func.HttpResponse(
            json.dumps({"error": str(e)}),
            status_code=500,
            mimetype="application/json"
        )
