import azure.functions as func
import json
import logging
from datetime import datetime, timedelta
from services.email_service import EmailService
from services.storage_service import StorageService

def main(mytimer: func.TimerRequest) -> None:
    """
    Daily function to check for follow-up emails that need to be sent
    Runs every day at 9 AM
    """
    try:
        logging.info('Daily follow-up checker started')
        
        # Initialize services
        email_service = EmailService()
        storage_service = StorageService()
        
        # Get items that need follow-up
        follow_up_items = storage_service.get_follow_up_queue()
        
        if not follow_up_items:
            logging.info('No follow-up items found')
            return
        
        logging.info(f'Found {len(follow_up_items)} items needing follow-up')
        
        # Get email templates
        templates = email_service.get_email_templates()
        
        processed_count = 0
        sent_count = 0
        completed_count = 0
        
        for item in follow_up_items:
            try:
                # Check for replies first
                if email_service.has_reply(item):
                    # Update status to completed
                    storage_service.update_follow_up_item(
                        item['id'], 
                        {'status': 'Completed', 'reply_detected': True}
                    )
                    completed_count += 1
                    logging.info(f'Reply detected for {item["to_email"]}, marking as completed')
                    continue
                
                # Determine which follow-up to send
                follow_up_stage = item.get('follow_up_stage', 1)
                
                if follow_up_stage == 1:
                    # Send first follow-up
                    template = templates['follow_up_1']
                    message_id = email_service.send_email(
                        to_email=item['to_email'],
                        subject=template['subject'],
                        body=template['body'],
                        reply_to_message_id=item.get('message_id')
                    )
                    
                    if message_id:
                        # Update status after sending follow-up 1
                        storage_service.update_follow_up_item(
                            item['id'],
                            {
                                'status': 'FollowedUp',
                                'last_email_sent': datetime.utcnow().isoformat(),
                                'follow_up_due_date': (datetime.utcnow() + timedelta(days=3)).isoformat(),
                                'follow_up_stage': 2,
                                'message_id': message_id
                            }
                        )
                        sent_count += 1
                        logging.info(f'Follow-up 1 sent to {item["to_email"]}')
                    else:
                        logging.error(f'Failed to send follow-up 1 to {item["to_email"]}')
                
                elif follow_up_stage == 2:
                    # Send second follow-up
                    template = templates['follow_up_2']
                    message_id = email_service.send_email(
                        to_email=item['to_email'],
                        subject=template['subject'],
                        body=template['body'],
                        reply_to_message_id=item.get('message_id')
                    )
                    
                    if message_id:
                        # Update status after sending follow-up 2
                        storage_service.update_follow_up_item(
                            item['id'],
                            {
                                'status': 'Stage2Pending',
                                'last_email_sent': datetime.utcnow().isoformat(),
                                'follow_up_due_date': (datetime.utcnow() + timedelta(days=4)).isoformat(),
                                'follow_up_stage': 3,
                                'message_id': message_id
                            }
                        )
                        sent_count += 1
                        logging.info(f'Follow-up 2 sent to {item["to_email"]}')
                    else:
                        logging.error(f'Failed to send follow-up 2 to {item["to_email"]}')
                
                elif follow_up_stage == 3:
                    # Send final follow-up
                    template = templates['follow_up_2']  # Use same template for final
                    message_id = email_service.send_email(
                        to_email=item['to_email'],
                        subject=template['subject'],
                        body=template['body'],
                        reply_to_message_id=item.get('message_id')
                    )
                    
                    if message_id:
                        # Update status to closed after final follow-up
                        storage_service.update_follow_up_item(
                            item['id'],
                            {
                                'status': 'Closed',
                                'last_email_sent': datetime.utcnow().isoformat(),
                                'message_id': message_id
                            }
                        )
                        sent_count += 1
                        logging.info(f'Final follow-up sent to {item["to_email"]}')
                    else:
                        logging.error(f'Failed to send final follow-up to {item["to_email"]}')
                
                processed_count += 1
                
            except Exception as e:
                logging.error(f'Error processing follow-up for {item["to_email"]}: {str(e)}')
                continue
        
        # Log summary
        logging.info(f'Daily follow-up checker completed:')
        logging.info(f'  - Processed: {processed_count} items')
        logging.info(f'  - Emails sent: {sent_count}')
        logging.info(f'  - Completed (replies): {completed_count}')
        
    except Exception as e:
        logging.error(f'Error in daily follow-up checker: {str(e)}')
        raise
