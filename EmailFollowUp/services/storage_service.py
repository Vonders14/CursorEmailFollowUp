import os
import json
from datetime import datetime, timedelta
from azure.data.tables import TableServiceClient
from azure.core.exceptions import ResourceNotFoundError
import logging

class StorageService:
    def __init__(self):
        self.connection_string = os.environ.get('STORAGE_CONNECTION_STRING')
        self.table_name = os.environ.get('TABLE_NAME', 'EmailFollowUpQueue')
        self.table_client = None
        
        if self.connection_string:
            try:
                self.table_client = TableServiceClient.from_connection_string(self.connection_string)
            except Exception as e:
                logging.error(f"Error connecting to storage: {str(e)}")
    
    def create_follow_up_item(self, item_data):
        """Create a new follow-up item in the storage table"""
        try:
            if not self.table_client:
                logging.error("Storage client not initialized")
                return None
            
            # Generate unique ID
            item_id = f"followup_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{item_data['to_email'].replace('@', '_').replace('.', '_')}"
            
            # Prepare entity
            entity = {
                'PartitionKey': 'FollowUp',
                'RowKey': item_id,
                'id': item_id,
                'to_email': item_data['to_email'],
                'subject': item_data['subject'],
                'body': item_data['body'],
                'status': 'Pending',
                'created_date': datetime.utcnow().isoformat(),
                'follow_up_due_date': item_data['follow_up_due_date'],
                'follow_up_stage': 1,
                'message_id': item_data.get('message_id', ''),
                'reply_detected': False,
                'last_email_sent': '',
                'notes': item_data.get('notes', '')
            }
            
            # Insert entity
            self.table_client.get_table_client(self.table_name).create_entity(entity)
            logging.info(f"Created follow-up item: {item_id}")
            return item_id
            
        except Exception as e:
            logging.error(f"Error creating follow-up item: {str(e)}")
            return None
    
    def get_follow_up_queue(self):
        """Get all items that need follow-up"""
        try:
            if not self.table_client:
                return []
            
            # Get current time
            now = datetime.utcnow()
            
            # Query for items that need follow-up
            entities = self.table_client.get_table_client(self.table_name).list_entities(
                filter="PartitionKey eq 'FollowUp' and (status eq 'Pending' or status eq 'FollowedUp' or status eq 'Stage2Pending')"
            )
            
            follow_up_items = []
            for entity in entities:
                # Check if follow-up is due
                follow_up_due = datetime.fromisoformat(entity['follow_up_due_date'].replace('Z', '+00:00'))
                if follow_up_due <= now:
                    follow_up_items.append(dict(entity))
            
            return follow_up_items
            
        except Exception as e:
            logging.error(f"Error getting follow-up queue: {str(e)}")
            return []
    
    def get_all_items(self, status_filter=None):
        """Get all items, optionally filtered by status"""
        try:
            if not self.table_client:
                return []
            
            # Build filter
            filter_query = "PartitionKey eq 'FollowUp'"
            if status_filter:
                filter_query += f" and status eq '{status_filter}'"
            
            entities = self.table_client.get_table_client(self.table_name).list_entities(
                filter=filter_query
            )
            
            return [dict(entity) for entity in entities]
            
        except Exception as e:
            logging.error(f"Error getting all items: {str(e)}")
            return []
    
    def update_follow_up_item(self, item_id, update_data):
        """Update a follow-up item"""
        try:
            if not self.table_client:
                return False
            
            # Get existing entity
            entity = self.table_client.get_table_client(self.table_name).get_entity(
                partition_key='FollowUp',
                row_key=item_id
            )
            
            # Update fields
            for key, value in update_data.items():
                entity[key] = value
            
            # Update entity
            self.table_client.get_table_client(self.table_name).update_entity(entity)
            logging.info(f"Updated follow-up item: {item_id}")
            return True
            
        except Exception as e:
            logging.error(f"Error updating follow-up item: {str(e)}")
            return False
    
    def delete_follow_up_item(self, item_id):
        """Delete a follow-up item"""
        try:
            if not self.table_client:
                return False
            
            self.table_client.get_table_client(self.table_name).delete_entity(
                partition_key='FollowUp',
                row_key=item_id
            )
            logging.info(f"Deleted follow-up item: {item_id}")
            return True
            
        except Exception as e:
            logging.error(f"Error deleting follow-up item: {str(e)}")
            return False
    
    def get_statistics(self):
        """Get statistics about follow-up items"""
        try:
            if not self.table_client:
                return {}
            
            all_items = self.get_all_items()
            
            stats = {
                'total': len(all_items),
                'pending': len([item for item in all_items if item['status'] == 'Pending']),
                'followed_up': len([item for item in all_items if item['status'] == 'FollowedUp']),
                'stage2_pending': len([item for item in all_items if item['status'] == 'Stage2Pending']),
                'completed': len([item for item in all_items if item['status'] == 'Completed']),
                'closed': len([item for item in all_items if item['status'] == 'Closed'])
            }
            
            return stats
            
        except Exception as e:
            logging.error(f"Error getting statistics: {str(e)}")
            return {}
    
    def create_table_if_not_exists(self):
        """Create the table if it doesn't exist"""
        try:
            if not self.table_client:
                return False
            
            # Try to create the table
            self.table_client.create_table(self.table_name)
            logging.info(f"Created table: {self.table_name}")
            return True
            
        except Exception as e:
            if "TableAlreadyExists" in str(e):
                logging.info(f"Table {self.table_name} already exists")
                return True
            else:
                logging.error(f"Error creating table: {str(e)}")
                return False
