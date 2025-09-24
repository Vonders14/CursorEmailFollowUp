#!/usr/bin/env python3
"""
Simple Azure Setup Script for Email Follow-up System
This script uses shorter, guaranteed-valid names
"""

import subprocess
import json
import time
import os
from datetime import datetime

def run_command(command, description=""):
    """Run a command and return the output"""
    print(f"🔄 {description}")
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True, check=True)
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        print(f"❌ Error: {e.stderr}")
        return None

def check_prerequisites():
    """Check if required tools are installed"""
    print("🔍 Checking prerequisites...")
    
    # Check Azure CLI
    if not run_command("az --version", "Checking Azure CLI"):
        print("❌ Azure CLI not found. Please install it first.")
        return False
    
    # Check if logged in
    if not run_command("az account show", "Checking Azure login"):
        print("❌ Not logged into Azure CLI. Please run 'az login' first.")
        return False
    
    print("✅ Prerequisites check passed")
    return True

def create_resource_group():
    """Create Azure resource group"""
    print("\n📦 Creating resource group...")
    
    resource_group = "email-followup-rg"
    location = "eastus"
    
    command = f"az group create --name {resource_group} --location {location}"
    if run_command(command, "Creating resource group"):
        print(f"✅ Resource group created: {resource_group}")
        return resource_group
    return None

def create_storage_account():
    """Create Azure storage account with valid name"""
    print("\n💾 Creating storage account...")
    
    # Use a simple, guaranteed-valid name
    timestamp = str(int(time.time()))[-8:]  # Last 8 digits of timestamp
    storage_account = f"emailup{timestamp}"  # Will be 12-13 characters, well under 24 limit
    resource_group = "email-followup-rg"
    
    command = f"az storage account create --name {storage_account} --resource-group {resource_group} --location eastus --sku Standard_LRS"
    if run_command(command, "Creating storage account"):
        print(f"✅ Storage account created: {storage_account}")
        
        # Get connection string
        command = f"az storage account show-connection-string --name {storage_account} --resource-group {resource_group} --query connectionString --output tsv"
        connection_string = run_command(command, "Getting connection string")
        
        if connection_string:
            print("✅ Storage connection string obtained")
            return storage_account, connection_string
    
    return None, None

def create_function_app(storage_account):
    """Create Azure Function App"""
    print("\n⚡ Creating Function App...")
    
    timestamp = str(int(time.time()))[-6:]  # Last 6 digits
    function_app = f"email-func-{timestamp}"  # Shorter name
    resource_group = "email-followup-rg"
    
    command = f"az functionapp create --resource-group {resource_group} --consumption-plan-location eastus --runtime python --runtime-version 3.9 --functions-version 4 --name {function_app} --storage-account {storage_account} --os-type Linux"
    if run_command(command, "Creating Function App"):
        print(f"✅ Function App created: {function_app}")
        return function_app
    return None

def create_azure_ad_app():
    """Create Azure AD app registration"""
    print("\n🔐 Creating Azure AD app registration...")
    
    app_name = "Email Follow-up System"
    
    # Create app
    command = f"az ad app create --display-name \"{app_name}\" --sign-in-audience AzureADMyOrg"
    app_id = run_command(command, "Creating Azure AD app")
    
    if app_id:
        # Parse app ID from JSON output
        try:
            app_data = json.loads(app_id)
            app_id = app_data['appId']
            print(f"✅ Azure AD app created: {app_id}")
        except:
            print("❌ Error parsing app ID")
            return None, None, None
        
        # Create client secret
        command = f"az ad app credential reset --id {app_id}"
        secret_result = run_command(command, "Creating client secret")
        
        if secret_result:
            try:
                secret_data = json.loads(secret_result)
                client_secret = secret_data['password']
                print("✅ Client secret created")
            except:
                print("❌ Error parsing client secret")
                return None, None, None
        else:
            print("❌ Failed to create client secret")
            return None, None, None
        
        # Get tenant ID
        tenant_id = run_command("az account show --query tenantId --output tsv", "Getting tenant ID")
        if tenant_id:
            print(f"✅ Tenant ID: {tenant_id}")
            return app_id, client_secret, tenant_id
        else:
            print("❌ Failed to get tenant ID")
            return None, None, None
    else:
        print("❌ Failed to create Azure AD app")
        return None, None, None

def configure_api_permissions(app_id):
    """Configure API permissions for the app"""
    print("\n🔐 Configuring API permissions...")
    
    # Add Microsoft Graph permissions using the correct format
    permissions = [
        "Mail.Send",
        "Mail.ReadWrite", 
        "User.Read"
    ]
    
    for permission in permissions:
        command = f"az ad app permission add --id {app_id} --api 00000003-0000-0000-c000-000000000000 --api-permissions {permission}"
        run_command(command, f"Adding permission: {permission}")
    
    # Grant admin consent
    command = f"az ad app permission admin-consent --id {app_id}"
    if run_command(command, "Granting admin consent"):
        print("✅ API permissions configured")
        return True
    
    return False

def configure_function_app_settings(function_app, app_id, client_secret, tenant_id, connection_string):
    """Configure Function App settings"""
    print("\n⚙️  Configuring Function App settings...")
    
    resource_group = "email-followup-rg"
    
    command = f"""az functionapp config appsettings set \
        --name {function_app} \
        --resource-group {resource_group} \
        --settings \
            CLIENT_ID="{app_id}" \
            CLIENT_SECRET="{client_secret}" \
            TENANT_ID="{tenant_id}" \
            STORAGE_CONNECTION_STRING="{connection_string}" \
            TABLE_NAME="FollowUpQueue" \
            SEND_EMAILS="true" \
            LOG_LEVEL="INFO" """
    
    if run_command(command, "Configuring app settings"):
        print("✅ Function App settings configured")
        return True
    
    return False

def create_application_insights():
    """Create Application Insights"""
    print("\n📊 Creating Application Insights...")
    
    resource_group = "email-followup-rg"
    timestamp = str(int(time.time()))[-6:]
    app_name = f"email-insights-{timestamp}"
    
    command = f"az monitor app-insights component create --app {app_name} --location eastus --resource-group {resource_group}"
    if run_command(command, "Creating Application Insights"):
        print("✅ Application Insights created")
        
        # Get instrumentation key
        command = f"az monitor app-insights component show --app {app_name} --resource-group {resource_group} --query instrumentationKey --output tsv"
        instrumentation_key = run_command(command, "Getting instrumentation key")
        
        if instrumentation_key:
            print("✅ Instrumentation key obtained")
            return instrumentation_key
    
    return None

def deploy_function_app(function_app):
    """Deploy the Function App code"""
    print("\n🚀 Deploying Function App code...")
    
    if os.path.exists("requirements.txt"):
        command = f"func azure functionapp publish {function_app} --python"
        if run_command(command, "Deploying Function App"):
            print("✅ Function App deployed")
            return True
    else:
        print("⚠️  requirements.txt not found. Please run this script from the EmailFollowUp directory.")
        return False
    
    return False

def create_storage_table():
    """Create the storage table"""
    print("\n📋 Creating storage table...")
    
    if os.path.exists("setup_storage.py"):
        command = "python setup_storage.py"
        if run_command(command, "Creating storage table"):
            print("✅ Storage table created")
            return True
    else:
        print("⚠️  setup_storage.py not found. Please run this script from the EmailFollowUp directory.")
        return False
    
    return False

def main():
    """Main setup function"""
    print("🚀 Email Follow-up System - Simple Azure Setup")
    print("=" * 60)
    
    # Check prerequisites
    if not check_prerequisites():
        return False
    
    # Step 1: Create resource group
    resource_group = create_resource_group()
    if not resource_group:
        return False
    
    # Step 2: Create storage account
    storage_account, connection_string = create_storage_account()
    if not storage_account:
        return False
    
    # Step 3: Create Function App
    function_app = create_function_app(storage_account)
    if not function_app:
        return False
    
    # Step 4: Create Azure AD app
    app_id, client_secret, tenant_id = create_azure_ad_app()
    if not app_id:
        return False
    
    # Step 5: Configure API permissions
    if not configure_api_permissions(app_id):
        return False
    
    # Step 6: Configure Function App settings
    if not configure_function_app_settings(function_app, app_id, client_secret, tenant_id, connection_string):
        return False
    
    # Step 7: Create Application Insights
    instrumentation_key = create_application_insights()
    if instrumentation_key:
        # Add to Function App
        command = f"az functionapp config appsettings set --name {function_app} --resource-group {resource_group} --settings APPINSIGHTS_INSTRUMENTATIONKEY={instrumentation_key}"
        run_command(command, "Adding Application Insights to Function App")
    
    # Step 8: Deploy code
    deploy_function_app(function_app)
    
    # Step 9: Create storage table
    create_storage_table()
    
    # Final summary
    print("\n🎉 Azure Setup Complete!")
    print("=" * 30)
    print(f"📋 Configuration Summary:")
    print(f"  Resource Group: {resource_group}")
    print(f"  Storage Account: {storage_account}")
    print(f"  Function App: {function_app}")
    print(f"  Azure AD App: {app_id}")
    print(f"  Tenant ID: {tenant_id}")
    print()
    print(f"🔗 Function App URL: https://{function_app}.azurewebsites.net")
    print()
    print("🧪 Test the system:")
    print(f"  curl -X POST https://{function_app}.azurewebsites.net/api/send_initial_emails \\")
    print("    -H \"Content-Type: application/json\" \\")
    print("    -d '{\"emails\": [\"test@example.com\"]}'")
    print()
    print("📊 Monitor in Azure Portal:")
    print(f"  - Function App: {function_app}")
    print(f"  - Storage Account: {storage_account}")
    print("  - Application Insights: email-insights-{timestamp}")
    print()
    print("✅ Setup complete! Your email follow-up system is ready to use.")
    
    return True

if __name__ == "__main__":
    main()
