#!/usr/bin/env python3
"""
Setup script for Azure Storage Table
Creates the FollowUpQueue table if it doesn't exist
"""

import os
import sys
from azure.data.tables import TableServiceClient
from azure.core.exceptions import ResourceExistsError

def setup_storage():
    """Setup Azure Storage Table for the email follow-up system"""
    print("Setting up Azure Storage Table...")
    
    # Get connection string from environment
    connection_string = os.environ.get('STORAGE_CONNECTION_STRING')
    table_name = os.environ.get('TABLE_NAME', 'FollowUpQueue')
    
    if not connection_string:
        print("❌ STORAGE_CONNECTION_STRING environment variable not set")
        print("Please set it in your local.settings.json or environment variables")
        return False
    
    try:
        # Create table service client
        table_service = TableServiceClient.from_connection_string(connection_string)
        
        # Create table if it doesn't exist
        try:
            table_service.create_table(table_name)
            print(f"✅ Created table: {table_name}")
        except ResourceExistsError:
            print(f"ℹ️  Table {table_name} already exists")
        except Exception as e:
            print(f"❌ Error creating table: {str(e)}")
            return False
        
        # Test the connection
        table_client = table_service.get_table_client(table_name)
        
        # Try to list entities (this will fail if table doesn't exist)
        try:
            list(table_client.list_entities())
            print("✅ Table connection test successful")
        except Exception as e:
            print(f"❌ Table connection test failed: {str(e)}")
            return False
        
        print(f"🎉 Storage setup complete!")
        print(f"   Table: {table_name}")
        print(f"   Connection: {connection_string[:50]}...")
        
        return True
        
    except Exception as e:
        print(f"❌ Error setting up storage: {str(e)}")
        return False

if __name__ == "__main__":
    # Load environment variables from local.settings.json if it exists
    if os.path.exists('local.settings.json'):
        import json
        with open('local.settings.json', 'r') as f:
            settings = json.load(f)
            for key, value in settings.get('Values', {}).items():
                os.environ[key] = value
    
    success = setup_storage()
    sys.exit(0 if success else 1)
