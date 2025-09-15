# Telegram Calorie Tracker Bot Setup

## Requirements

Create a `requirements.txt` file:

```txt
python-telegram-bot==20.7
gspread==5.12.0
google-auth==2.23.4
google-auth-oauthlib==1.1.0
google-auth-httplib2==0.1.1
```

## Setup Steps

### 1. Create Telegram Bot

1. Message [@BotFather](https://t.me/BotFather) on Telegram
2. Send `/newbot`
3. Choose a name and username for your bot
4. Copy the bot token (keep it secure!)

### 2. Setup Google Sheets API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the Google Sheets API and Google Drive API
4. Create credentials:
   - Go to "Credentials" → "Create Credentials" → "Service Account"
   - Download the JSON credentials file
   - Rename it to `credentials.json`

### 3. Setup Google Sheets

1. Create a new Google Spreadsheet
2. Share it with the service account email (found in credentials.json)
3. Give "Editor" permissions

### 4. Environment Variables

Create a `.env` file or set environment variables:

```bash
TELEGRAM_BOT_TOKEN=your_bot_token_here
GOOGLE_CREDENTIALS_PATH=credentials.json
SPREADSHEET_NAME="Calorie Tracker"
```

### 5. Installation & Running

```bash
# Install dependencies
pip install -r requirements.txt

# Run the bot
python calorie_bot.py
```

## Usage

### Adding Calories
Send messages in this format:
- `apple 95`
- `breakfast 450 oatmeal with fruits`
- `lunch 650`
- `snack 200 nuts and yogurt`

### Commands
- `/start` - Show welcome message and instructions
- `/today` - View today's calorie summary
- `/summary 2024-01-15` - View summary for specific date

## Features

✅ **Date-wise tracking** - Each day gets its own sheet
✅ **Time stamps** - Records when each entry was made
✅ **Optional notes** - Add details about what you ate
✅ **Daily summaries** - View total calories and all entries
✅ **Historical data** - Check any previous date
✅ **Google Sheets integration** - Data stored in organized spreadsheet

## Spreadsheet Structure

Each date creates a new sheet with columns:
- **Time** - When the entry was made
- **Food Item** - What you ate
- **Calories** - Calorie count
- **Notes** - Optional additional details

## Deployment Options

### Local Development
Run directly on your computer for testing

### Cloud Deployment
- **Heroku**: Easy deployment with environment variables
- **Railway**: Simple Python app deployment
- **Google Cloud Run**: Serverless container deployment
- **VPS**: Any Linux server with Python

### Sample Deploy Script (Heroku)

```bash
# Install Heroku CLI
# Create Procfile:
echo "worker: python calorie_bot.py" > Procfile

# Deploy
heroku create your-calorie-bot
heroku config:set TELEGRAM_BOT_TOKEN=your_token
heroku config:set SPREADSHEET_NAME="Calorie Tracker"
# Upload credentials.json as config var or use base64 encoding

git add .
git commit -m "Deploy calorie bot"
git push heroku main
```

## Security Notes

- Keep your bot token secure
- Don't commit credentials.json to version control
- Use environment variables for sensitive data
- Consider restricting bot access to specific users if needed

## Troubleshooting

**Bot not responding:**
- Check if bot token is correct
- Verify environment variables are set
- Check logs for error messages

**Google Sheets errors:**
- Ensure service account has access to spreadsheet
- Verify credentials.json path is correct
- Check if APIs are enabled in Google Cloud Console
