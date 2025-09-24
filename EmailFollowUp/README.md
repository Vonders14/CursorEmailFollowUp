# Email Follow-up System

An automated email follow-up system built with Azure Functions and Python that sends initial emails and intelligently follows up based on reply detection.

## 🎯 Features

- **Automated Email Sending**: Send initial emails to multiple recipients
- **Smart Follow-up Scheduling**: Automatically schedule follow-ups based on timing
- **Reply Detection**: Stop follow-ups when recipients reply
- **Multi-Stage Follow-ups**: Different follow-up stages with varying intervals
- **Azure Storage Tables**: Reliable data storage for follow-up queue
- **Monitoring & Logging**: Full observability with Application Insights

## 🏗️ Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Initial       │    │   Daily          │    │   Azure         │
│   Email         │───▶│   Follow-up      │───▶│   Storage       │
│   Sender        │    │   Checker        │    │   Tables        │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Microsoft     │    │   Reply          │    │   Follow-up     │
│   Graph API     │    │   Detection      │    │   Queue         │
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

## 📁 Project Structure

```
EmailFollowUp/
├── services/
│   ├── email_service.py      # Microsoft Graph API integration
│   └── storage_service.py     # Azure Storage Tables operations
├── send_initial_emails/
│   └── __init__.py           # Initial email sending function
├── daily_follow_up_checker/
│   └── __init__.py           # Daily follow-up processing
├── scripts/
│   └── quick_azure_setup.py  # Automated Azure setup
├── requirements.txt          # Python dependencies
├── host.json                # Azure Functions configuration
├── local.settings.json.example # Environment variables template
├── setup_storage.py         # Storage table setup
├── test_system.py           # System testing
└── README.md               # This file
```

## 🚀 Quick Start

### 1. **Setup Azure Resources**
```bash
# Run the automated setup script
python scripts/quick_azure_setup.py
```

### 2. **Configure Environment**
```bash
# Copy and edit environment variables
cp local.settings.json.example local.settings.json
# Edit local.settings.json with your Azure credentials
```

### 3. **Setup Storage**
```bash
# Create the storage table
python setup_storage.py
```

### 4. **Test the System**
```bash
# Run comprehensive tests
python test_system.py
```

### 5. **Deploy to Azure**
```bash
# Deploy the Function App
func azure functionapp publish your-function-app-name
```

## ⚙️ Configuration

### Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `CLIENT_ID` | Azure AD app client ID | `12345678-1234-1234-1234-123456789012` |
| `CLIENT_SECRET` | Azure AD app client secret | `your-secret-value` |
| `TENANT_ID` | Azure AD tenant ID | `87654321-4321-4321-4321-210987654321` |
| `STORAGE_CONNECTION_STRING` | Azure Storage connection string | `DefaultEndpointsProtocol=https;AccountName=...` |
| `TABLE_NAME` | Storage table name | `FollowUpQueue` |
| `SEND_EMAILS` | Enable/disable email sending | `true` or `false` |
| `LOG_LEVEL` | Logging level | `INFO`, `DEBUG`, `ERROR` |

### Azure AD App Permissions

The system requires these Microsoft Graph permissions:
- `Mail.Send` - Send emails
- `Mail.ReadWrite` - Read and manage emails
- `User.Read` - Read user profile

## 📧 Email Flow

### 1. **Initial Email**
- Sent immediately when triggered
- Subject: "Quick question about your business"
- Follow-up scheduled for 2 days later

### 2. **Follow-up 1** (Day 2)
- Subject: "Re: Quick question about your business"
- Follow-up scheduled for 3 days later
- Status: `FollowedUp`

### 3. **Follow-up 2** (Day 5)
- Subject: "Re: Quick question about your business"
- Follow-up scheduled for 4 days later
- Status: `Stage2Pending`

### 4. **Final Follow-up** (Day 9)
- Subject: "Re: Quick question about your business"
- Status: `Closed` (no more follow-ups)

## 🔄 Status Flow

```
Pending → FollowedUp → Stage2Pending → Closed
    ↓           ↓            ↓
Completed (if reply detected)
```

## 🧪 Testing

### Test Individual Components
```bash
# Test email service
python -c "from services.email_service import EmailService; print('Email service OK')"

# Test storage service
python -c "from services.storage_service import StorageService; print('Storage service OK')"
```

### Test Full System
```bash
# Run comprehensive test suite
python test_system.py
```

### Test API Endpoints
```bash
# Test sending initial emails
curl -X POST https://your-function-app.azurewebsites.net/api/send_initial_emails \
  -H "Content-Type: application/json" \
  -d '{"emails": ["test@example.com"]}'

# Test follow-up checker
curl -X POST https://your-function-app.azurewebsites.net/api/daily_follow_up_checker
```

## 📊 Monitoring

### Azure Portal
- **Function App**: Monitor execution logs
- **Storage Account**: View follow-up queue data
- **Application Insights**: Performance and error tracking

### Logs
- All operations are logged with timestamps
- Reply detection results
- Email sending status
- Storage operations

## 🛠️ Troubleshooting

### Common Issues

1. **Authentication Errors**
   - Check `CLIENT_ID`, `CLIENT_SECRET`, `TENANT_ID`
   - Verify Azure AD app permissions are granted

2. **Storage Errors**
   - Verify `STORAGE_CONNECTION_STRING`
   - Check table exists: `python setup_storage.py`

3. **Email Sending Issues**
   - Check `SEND_EMAILS` setting
   - Verify `Mail.Send` permission

### Debug Steps

1. **Check Environment Variables**
   ```bash
   python -c "import os; print('CLIENT_ID:', os.environ.get('CLIENT_ID'))"
   ```

2. **Test Storage Connection**
   ```bash
   python setup_storage.py
   ```

3. **Run System Tests**
   ```bash
   python test_system.py
   ```

## 💰 Cost Estimation

For typical usage (100 emails/month):
- **Function App**: ~$0.20/month
- **Storage Account**: ~$0.01/month
- **Application Insights**: ~$0.50/month
- **Total**: ~$0.71/month

## 🔒 Security

- **Azure AD Authentication**: Secure OAuth 2.0 flow
- **Client Credentials**: Stored securely in Azure
- **HTTPS Only**: All communications encrypted
- **Least Privilege**: Minimal required permissions

## 📈 Scaling

The system automatically scales with Azure Functions:
- **Consumption Plan**: Pay per execution
- **Auto-scaling**: Handles traffic spikes
- **Storage Tables**: NoSQL scalability
- **Global Deployment**: Multi-region support

## 🎯 Use Cases

- **Sales Outreach**: Automated follow-up sequences
- **Customer Support**: Follow-up on support tickets
- **Marketing**: Nurture campaign automation
- **Recruiting**: Candidate follow-up sequences
- **Partnership**: Business development follow-ups

## 📞 Support

If you encounter issues:
1. Check the logs in Azure Portal
2. Verify all environment variables
3. Test individual components
4. Check Azure AD permissions

## 🚀 Next Steps

1. **Customize Email Templates**: Edit templates in `email_service.py`
2. **Adjust Follow-up Timing**: Modify intervals in the functions
3. **Add More Stages**: Extend the follow-up sequence
4. **Integrate CRM**: Connect to your existing systems
5. **Analytics**: Add reporting and analytics

---

**Built with ❤️ using Azure Functions, Python, and Microsoft Graph API**
