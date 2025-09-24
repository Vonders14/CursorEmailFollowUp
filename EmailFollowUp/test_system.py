#!/usr/bin/env python3
"""
Test script for the Email Follow-up System
Tests all components of the system
"""

import os
import sys
import json
from datetime import datetime, timedelta

def load_environment():
    """Load environment variables from local.settings.json if it exists"""
    if os.path.exists('local.settings.json'):
        with open('local.settings.json', 'r') as f:
            settings = json.load(f)
            for key, value in settings.get('Values', {}).items():
                os.environ[key] = value
        print("✅ Loaded environment from local.settings.json")
    else:
        print("⚠️  local.settings.json not found, using system environment variables")

def test_environment():
    """Test if all required environment variables are set"""
    print("\n🧪 Testing: Environment Variables")
    print("-" * 40)
    
    required_vars = [
        'CLIENT_ID', 'CLIENT_SECRET', 'TENANT_ID',
        'STORAGE_CONNECTION_STRING', 'TABLE_NAME'
    ]
    
    missing_vars = []
    for var in required_vars:
        if not os.environ.get(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Missing environment variables: {', '.join(missing_vars)}")
        print("Please set these in your local.settings.json or environment variables")
        return False
    else:
        print("✅ All required environment variables are set")
        return True

def test_email_service():
    """Test email service functionality"""
    print("\n🧪 Testing: Email Service")
    print("-" * 40)
    
    try:
        from services.email_service import EmailService
        
        email_service = EmailService()
        
        # Test getting access token
        token = email_service.get_access_token()
        if token:
            print("✅ Access token obtained successfully")
        else:
            print("❌ Failed to get access token")
            return False
        
        # Test getting templates
        templates = email_service.get_email_templates()
        if templates and 'initial' in templates:
            print("✅ Email templates loaded successfully")
        else:
            print("❌ Failed to load email templates")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
        return False

def test_storage_operations():
    """Test storage operations"""
    print("\n🧪 Testing: Storage Operations")
    print("-" * 40)
    
    try:
        from services.storage_service import StorageService
        
        storage_service = StorageService()
        
        # Test getting all items
        all_items = storage_service.get_all_items()
        print(f"📋 Found {len(all_items)} items in storage")
        
        # Test getting pending items
        pending_items = storage_service.get_all_items(status_filter="Pending")
        print(f"⏳ Found {len(pending_items)} pending items")
        
        # Test getting follow-up queue
        follow_up_items = storage_service.get_follow_up_queue()
        print(f"📬 Found {len(follow_up_items)} items needing follow-up")
        
        # Test getting statistics
        stats = storage_service.get_statistics()
        print(f"📊 Statistics: {stats}")
        
        return True
        
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
        return False

def test_send_initial_emails():
    """Test sending initial emails"""
    print("\n🧪 Testing: Send Initial Emails")
    print("-" * 40)
    
    try:
        from services.email_service import EmailService
        from services.storage_service import StorageService
        
        email_service = EmailService()
        storage_service = StorageService()
        
        # Test email (won't actually send if SEND_EMAILS is false)
        test_email = "test@example.com"
        templates = email_service.get_email_templates()
        initial_template = templates['initial']
        
        print(f"📧 Would send email to: {test_email}")
        print(f"📧 Subject: {initial_template['subject']}")
        
        # Test creating follow-up item
        follow_up_due_date = (datetime.utcnow() + timedelta(days=2)).isoformat()
        
        queue_item = {
            'to_email': test_email,
            'subject': initial_template['subject'],
            'body': initial_template['body'],
            'follow_up_due_date': follow_up_due_date,
            'message_id': 'test-message-id',
            'notes': 'Test email'
        }
        
        item_id = storage_service.create_follow_up_item(queue_item)
        if item_id:
            print(f"✅ Follow-up item created: {item_id}")
            
            # Clean up test item
            storage_service.delete_follow_up_item(item_id)
            print("🧹 Test item cleaned up")
        else:
            print("❌ Failed to create follow-up item")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
        return False

def test_daily_follow_up_checker():
    """Test daily follow-up checker"""
    print("\n🧪 Testing: Daily Follow-up Checker")
    print("-" * 40)
    
    try:
        from services.storage_service import StorageService
        
        storage_service = StorageService()
        
        # Get follow-up queue
        follow_up_items = storage_service.get_follow_up_queue()
        print(f"📬 Found {len(follow_up_items)} items needing follow-up")
        
        # Show details of items
        for item in follow_up_items[:3]:  # Show first 3 items
            print(f"  - {item['to_email']} (Stage {item.get('follow_up_stage', 1)})")
        
        if len(follow_up_items) > 3:
            print(f"  ... and {len(follow_up_items) - 3} more items")
        
        return True
        
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
        return False

def main():
    """Run all tests"""
    print("🚀 Email Follow-up System - Test Suite")
    print("=" * 50)
    
    # Load environment
    load_environment()
    
    # Run tests
    tests = [
        ("Environment Variables", test_environment),
        ("Email Service", test_email_service),
        ("Storage Operations", test_storage_operations),
        ("Send Initial Emails", test_send_initial_emails),
        ("Daily Follow-up Checker", test_daily_follow_up_checker)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ Test {test_name} failed with exception: {str(e)}")
            results.append((test_name, False))
    
    # Summary
    print("\n📊 Test Results Summary")
    print("=" * 30)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
        if result:
            passed += 1
    
    print(f"\n🎯 Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Your system is ready to use.")
        return True
    else:
        print("⚠️  Some tests failed. Please check the errors above.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
