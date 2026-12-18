# 🦊 Word Fox - Spanish Learning Telegram Bot

Word Fox is a friendly Telegram bot built with Python and `aiogram 3` that helps you learn Spanish vocabulary. You can add words with translations, view your personal list, delete words, practice quizzes with streak & mistake tracking, get AI-powered word suggestions, and load 15 common starter words instantly with SQLite database storage per user.

---

## ✨ Features

- **📚 My Words:** View all your saved Spanish-English word pairs (with mistake counts).
- **➕ Add Word:** Add custom words with translations using an interactive step-by-step wizard.
- **✨ Add Starter Words:** Instantly load 15 common Spanish words into your vocabulary.
- **🗑️ Delete Word:** Remove words from your list using inline buttons.
- **🎯 Practice:** Test your knowledge with a 5-question quiz. Automatically prioritizes your most missed words first and tracks mistakes & daily learning streaks!
- **🤖 Suggest words:** Ask for any topic and use Google Gemini (`GEMINI_API_KEY` and `GEMINI_MODEL` in `.env`) to get 5 AI-powered word suggestions with translations, choosing which ones to save.
- **👤 My Profile:** View your current daily learning streak and your top 3 hardest words (most missed).

---

## 🛠️ Prerequisites

- Python 3.8 or higher installed on your computer.
- A Telegram account and a bot token from [@BotFather](https://t.me/BotFather).
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/).

---

## 🚀 Steps to Run the Bot

### 1. Open Terminal in the Project Folder
Navigate to your project directory:
```bash
cd /Users/sgonflockdatt/Desktop/wordfox
```

### 2. Create and Activate a Virtual Environment
```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Your Environment Variables
Create a file named `.env` in the project root directory (you can copy `.env.example` to `.env`):
```bash
cp .env.example .env
```
Open `.env` in any text editor and fill in your Telegram Bot Token and Gemini API Key:
```env
BOT_TOKEN=your_telegram_bot_token_here
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
```

### 5. Run the Bot
```bash
python bot.py
```

Open Telegram, search for your bot, send `/start`, and start learning Spanish with Word Fox! 🦊🇪🇸
