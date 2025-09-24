# Complete Azure Setup Guide

This guide will walk you through setting up the entire email follow-up system in Azure.

## 🎯 What We'll Create

1. **Azure Function App** - Runs the email follow-up logic
2. **Azure Storage Account** - Stores the follow-up queue
3. **Azure AD App Registration** - For Microsoft Graph API access
4. **Application Insights** - For monitoring and logging

## 📋 Prerequisites

- Azure subscription
- Azure CLI installed (`az --version`)
- Azure Functions Core Tools (`func --version`)

## 🚀 Step 1: Create Resource Group

```bash
# Create resource group
az group create \
  --name email-followup-rg \
  --location eastus
```

## 🚀 Step 2: Create Storage Account

```bash
# Create storage account
az storage account create \
  --name emailfollowupstorage \
  --resource-group email-followup-rg \
  --location eastus \
  --sku Standard_LRS

# Get connection string
az storage account show-connection-string \
  --name emailfollowupstorage \
  --resource-group email-followup-rg \
  --query connectionString \
  --output tsv
```

**Save the connection string** - you'll need it later!

## 🚀 Step 3: Create Function App

```bash
# Create Function App
az functionapp create \
  --resource-group email-followup-rg \
  --consumption-plan-location eastus \
  --runtime python \
  --runtime-version 3.9 \
  --functions-version 4 \
  --name email-followup-func \
  --storage-account emailfollowupstorage
```

## 🚀 Step 4: Create Azure AD App Registration

### Option A: Using Azure CLI (Recommended)

```bash
# Create app registration
az ad app create \
  --display-name "Email Follow-up System" \
  --sign-in-audience AzureADMyOrg

# Get the app ID
APP_ID=$(az ad app list --display-name "Email Follow-up System" --query [0].appId --output tsv)
echo "App ID: $APP_ID"

# Create client secret
az ad app credential reset --id $APP_ID

# Get tenant ID
TENANT_ID=$(az account show --query tenantId --output tsv)
echo "Tenant ID: $TENANT_ID"
```

### Option B: Using Azure Portal

1. Go to **Azure Portal** → **Azure Active Directory**
2. Click **App registrations** → **New registration**
3. Fill in:
   - **Name**: Email Follow-up System
   - **Supported account types**: Accounts in this organizational directory only
4. Click **Register**
5. Copy the **Application (client) ID** and **Directory (tenant) ID**
6. Go to **Certificates & secrets** → **New client secret**
7. Add description: "Email Follow-up Secret"
8. Expires: 24 months
9. Click **Add** and copy the secret **VALUE**

## 🚀 Step 5: Configure API Permissions

```bash
# Add Microsoft Graph permissions
az ad app permission add \
  --id $APP_ID \
  --api 00000003-0000-0000-c000-000000000000 \
  --api-permissions Mail.Send=Role

az ad app permission add \
  --id $APP_ID \
  --api 00000003-0000-0000-c000-000000000000 \
  --api-permissions Mail.ReadWrite=Role

az ad app permission add \
  --id $APP_ID \
  --api 00000003-0000-0000-c000-000000000000 \
  --api-permissions User.Read=Role

# Grant admin consent
az ad app permission admin-consent --id $APP_ID
```

## 🚀 Step 6: Configure Function App Settings

```bash
# Set app settings
az functionapp config appsettings set \
  --name email-followup-func \
  --resource-group email-followup-rg \
  --settings \
    CLIENT_ID="your-app-id" \
    CLIENT_SECRET="your-client-secret" \
    TENANT_ID="your-tenant-id" \
    STORAGE_CONNECTION_STRING="your-storage-connection-string" \
    TABLE_NAME="FollowUpQueue" \
    SEND_EMAILS="true" \
    LOG_LEVEL="INFO"
```

## 🚀 Step 7: Deploy the Code

```bash
# Deploy the Function App
func azure functionapp publish email-followup-func
```

## 🚀 Step 8: Setup Storage Table

```bash
# Create the storage table
python setup_storage.py
```

Or manually:
1. Go to your storage account in Azure Portal
2. Tables → Create table
3. Name: FollowUpQueue

## 🚀 Step 9: Test the System

```bash
# Test locally first
python test_system.py

# Test the deployed functions
curl -X POST https://email-followup-func.azurewebsites.net/api/send_initial_emails \
  -H "Content-Type: application/json" \
  -d '{"emails": ["test@example.com"]}'
```

## 🚀 Step 10: Setup Scheduled Triggers

### Option A: Using Azure Portal

1. Go to your Function App in Azure Portal
2. Functions → Create function
3. Choose **Timer trigger**
4. Name: `daily-follow-up-timer`
5. Schedule: `0 0 9 * * *` (daily at 9 AM)
6. Copy the code from `daily_follow_up_checker/__init__.py`

### Option B: Using Azure CLI

```bash
# Create timer trigger
az functionapp function create \
  --name email-followup-func \
  --resource-group email-followup-rg \
  --function-name daily-follow-up-timer \
  --template "TimerTrigger" \
  --schedule "0 0 9 * * *"
```

## 📊 Monitoring Setup

### Application Insights

```bash
# Create Application Insights
az monitor app-insights component create \
  --app email-followup-insights \
  --location eastus \
  --resource-group email-followup-rg

# Get instrumentation key
INSTRUMENTATION_KEY=$(az monitor app-insights component show \
  --app email-followup-insights \
  --resource-group email-followup-rg \
  --query instrumentationKey \
  --output tsv)

# Add to Function App
az functionapp config appsettings set \
  --name email-followup-func \
  --resource-group email-followup-rg \
  --settings APPINSIGHTS_INSTRUMENTATIONKEY=$INSTRUMENTATION_KEY
```

## 🔧 Configuration Summary

Your final configuration should look like this:

```json
{
  "CLIENT_ID": "your-azure-ad-app-id",
  "CLIENT_SECRET": "your-client-secret",
  "TENANT_ID": "your-tenant-id",
  "STORAGE_CONNECTION_STRING": "DefaultEndpointsProtocol=https;AccountName=emailfollowupstorage;AccountKey=yourkey;EndpointSuffix=core.windows.net",
  "TABLE_NAME": "FollowUpQueue",
  "SEND_EMAILS": "true",
  "LOG_LEVEL": "INFO"
}
```

## 🧪 Testing the Complete System

### 1. Test Initial Email Sending

```bash
curl -X POST https://email-followup-func.azurewebsites.net/api/send_initial_emails \
  -H "Content-Type: application/json" \
  -d '{
    "emails": [
      "test1@example.com",
      "test2@example.com",
      "test3@example.com"
    ]
  }'
```

### 2. Test Follow-up Checker

```bash
curl -X POST https://email-followup-func.azurewebsites.net/api/daily_follow_up_checker
```

### 3. Monitor in Azure Portal

1. **Function App** → Monitor → Logs
2. **Storage Account** → Tables → FollowUpQueue
3. **Application Insights** → Live Metrics

## 📈 Cost Estimation

For a typical usage (100 emails/month):

- **Function App**: ~$0.20/month
- **Storage Account**: ~$0.01/month
- **Application Insights**: ~$0.50/month
- **Total**: ~$0.71/month

## 🛠️ Troubleshooting

### Common Issues

1. **Authentication Errors**
   - Check CLIENT_ID, CLIENT_SECRET, TENANT_ID
   - Verify app permissions are granted

2. **Storage Errors**
   - Verify STORAGE_CONNECTION_STRING
   - Check table exists

3. **Email Sending Issues**
   - Check SEND_EMAILS setting
   - Verify Mail.Send permission

### Debug Steps

1. Check Function App logs
2. Verify app settings
3. Test individual components
4. Check Azure AD app permissions

## 🎉 You're Done!

Your email follow-up system is now running in Azure with:

✅ **Automated email sending**  
✅ **Smart follow-up scheduling**  
✅ **Reply detection**  
✅ **Multi-stage follow-ups**  
✅ **Monitoring and logging**  

The system will automatically:
1. Send initial emails when triggered
2. Check for follow-ups daily at 9 AM
3. Send appropriate follow-up emails
4. Stop follow-ups when replies are detected
5. Track everything in Azure Storage Tables

## 📞 Support

If you run into issues:
1. Check the logs in Azure Portal
2. Verify all app settings
3. Test individual components
4. Check Azure AD permissions

The system is now production-ready! 🚀
