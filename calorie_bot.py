import os
import logging
from datetime import datetime
import gspread
from google.oauth2.service_account import Credentials
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import re

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class CalorieTracker:
    def __init__(self, credentials_path, spreadsheet_name):
        # Initialize Google Sheets
        self.scope = [
            'https://spreadsheets.google.com/feeds',
            'https://www.googleapis.com/auth/drive'
        ]
        self.creds = Credentials.from_service_account_file(credentials_path, scopes=self.scope)
        self.client = gspread.authorize(self.creds)
        self.spreadsheet_name = spreadsheet_name
        
    def get_or_create_sheet(self, date_str):
        """Get or create a sheet for the given date"""
        try:
            spreadsheet = self.client.open(self.spreadsheet_name)
        except gspread.SpreadsheetNotFound:
            # Create new spreadsheet if it doesn't exist
            spreadsheet = self.client.create(self.spreadsheet_name)
            
        try:
            worksheet = spreadsheet.worksheet(date_str)
        except gspread.WorksheetNotFound:
            # Create new worksheet for the date
            worksheet = spreadsheet.add_worksheet(title=date_str, rows="100", cols="20")
            # Add headers
            worksheet.update('A1:D1', [['Time', 'Food Item', 'Calories', 'Notes']])
            
        return worksheet
    
    def add_calorie_entry(self, food_item, calories, notes=""):
        """Add a calorie entry to today's sheet"""
        now = datetime.now()
        date_str = now.strftime('%Y-%m-%d')
        time_str = now.strftime('%H:%M')
        
        worksheet = self.get_or_create_sheet(date_str)
        
        # Find next empty row
        values = worksheet.get_all_values()
        next_row = len(values) + 1
        
        # Add the entry
        worksheet.update(f'A{next_row}:D{next_row}', 
                        [[time_str, food_item, calories, notes]])
        
        return date_str, next_row
    
    def get_daily_summary(self, date_str=None):
        """Get summary of calories for a specific date"""
        if not date_str:
            date_str = datetime.now().strftime('%Y-%m-%d')
            
        try:
            worksheet = self.get_or_create_sheet(date_str)
            values = worksheet.get_all_values()[1:]  # Skip header row
            
            total_calories = 0
            entries = []
            
            for row in values:
                if len(row) >= 3 and row[0]:  # Check if row has data
                    try:
                        calories = int(row[2])
                        total_calories += calories
                        entries.append({
                            'time': row[0],
                            'food': row[1],
                            'calories': calories,
                            'notes': row[3] if len(row) > 3 else ''
                        })
                    except ValueError:
                        continue
                        
            return total_calories, entries
        except Exception as e:
            logger.error(f"Error getting daily summary: {e}")
            return 0, []

# Initialize the calorie tracker
tracker = None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send a message when the command /start is issued."""
    welcome_message = """
🍎 Welcome to Calorie Tracker Bot! 🍎

Here's how to use me:

📝 **Add calories:**
- Send: "apple 95" 
- Send: "breakfast 450 oatmeal with fruits"
- Send: "lunch 650"

📊 **View daily summary:**
- Send: /today

📅 **View specific date:**
- Send: /summary 2024-01-15

💡 **Format:** [food item] [calories] [optional notes]

Let's start tracking your calories! 🎯
    """
    await update.message.reply_text(welcome_message)

async def add_calories(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle calorie entries"""
    global tracker
    if not tracker:
        await update.message.reply_text("❌ Bot not properly configured. Please contact admin.")
        return
        
    message_text = update.message.text.strip()
    
    # Parse the message using regex
    # Format: "food_item calories [notes]"
    pattern = r'^(.+?)\s+(\d+)(?:\s+(.+))?$'
    match = re.match(pattern, message_text)
    
    if not match:
        await update.message.reply_text(
            "❌ Invalid format!\n\n"
            "Please use: **[food item] [calories] [optional notes]**\n\n"
            "Examples:\n"
            "• apple 95\n"
            "• breakfast 450 oatmeal with banana\n"
            "• lunch 650"
        )
        return
    
    food_item = match.group(1).strip()
    calories = int(match.group(2))
    notes = match.group(3).strip() if match.group(3) else ""
    
    try:
        date_str, row_num = tracker.add_calorie_entry(food_item, calories, notes)
        
        # Get updated daily total
        total_calories, _ = tracker.get_daily_summary(date_str)
        
        success_message = f"""
✅ **Added successfully!**

🍽️ **Food:** {food_item}
🔥 **Calories:** {calories}
📝 **Notes:** {notes if notes else 'None'}

📊 **Today's total:** {total_calories} calories
📅 **Date:** {date_str}
        """
        
        await update.message.reply_text(success_message)
        
    except Exception as e:
        logger.error(f"Error adding calorie entry: {e}")
        await update.message.reply_text("❌ Error saving data. Please try again.")

async def today_summary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show today's calorie summary"""
    global tracker
    if not tracker:
        await update.message.reply_text("❌ Bot not properly configured. Please contact admin.")
        return
        
    try:
        total_calories, entries = tracker.get_daily_summary()
        date_str = datetime.now().strftime('%Y-%m-%d')
        
        if not entries:
            await update.message.reply_text(f"📅 **{date_str}**\n\n🤷‍♂️ No entries yet today!")
            return
            
        summary_message = f"📅 **{date_str}**\n\n"
        summary_message += f"🔥 **Total Calories:** {total_calories}\n\n"
        summary_message += "📋 **Entries:**\n"
        
        for entry in entries:
            notes_text = f" - {entry['notes']}" if entry['notes'] else ""
            summary_message += f"• {entry['time']} | {entry['food']} | {entry['calories']} cal{notes_text}\n"
            
        await update.message.reply_text(summary_message)
        
    except Exception as e:
        logger.error(f"Error getting today's summary: {e}")
        await update.message.reply_text("❌ Error retrieving data. Please try again.")

async def date_summary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show summary for a specific date"""
    global tracker
    if not tracker:
        await update.message.reply_text("❌ Bot not properly configured. Please contact admin.")
        return
        
    if not context.args:
        await update.message.reply_text(
            "❌ Please provide a date!\n\n"
            "Format: `/summary YYYY-MM-DD`\n"
            "Example: `/summary 2024-01-15`"
        )
        return
        
    date_str = context.args[0]
    
    # Validate date format
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
    except ValueError:
        await update.message.reply_text(
            "❌ Invalid date format!\n\n"
            "Please use: `YYYY-MM-DD`\n"
            "Example: `2024-01-15`"
        )
        return
        
    try:
        total_calories, entries = tracker.get_daily_summary(date_str)
        
        if not entries:
            await update.message.reply_text(f"📅 **{date_str}**\n\n🤷‍♂️ No entries found for this date!")
            return
            
        summary_message = f"📅 **{date_str}**\n\n"
        summary_message += f"🔥 **Total Calories:** {total_calories}\n\n"
        summary_message += "📋 **Entries:**\n"
        
        for entry in entries:
            notes_text = f" - {entry['notes']}" if entry['notes'] else ""
            summary_message += f"• {entry['time']} | {entry['food']} | {entry['calories']} cal{notes_text}\n"
            
        await update.message.reply_text(summary_message)
        
    except Exception as e:
        logger.error(f"Error getting summary for {date_str}: {e}")
        await update.message.reply_text("❌ Error retrieving data. Please try again.")

def main():
    """Start the bot"""
    global tracker
    
    # Configuration - Replace with your actual values
    BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
    CREDENTIALS_PATH = os.getenv('GOOGLE_CREDENTIALS_PATH', 'credentials.json')
    SPREADSHEET_NAME = os.getenv('SPREADSHEET_NAME', 'Calorie Tracker')
    
    if not BOT_TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN environment variable is required!")
        return
        
    try:
        # Initialize calorie tracker
        tracker = CalorieTracker(CREDENTIALS_PATH, SPREADSHEET_NAME)
        print("✅ Google Sheets connection established")
    except Exception as e:
        print(f"❌ Failed to initialize Google Sheets: {e}")
        return
    
    # Create the Application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("today", today_summary))
    application.add_handler(CommandHandler("summary", date_summary))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, add_calories))
    
    # Run the bot
    print("🤖 Bot is starting...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
