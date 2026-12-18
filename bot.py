import asyncio
import logging
import os
import random
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from google import genai
import database

# 1. Load environment variables from .env file
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

if not BOT_TOKEN:
    raise ValueError(
        "No BOT_TOKEN found in environment variables. "
        "Please create a .env file with BOT_TOKEN=your_token"
    )

# Initialize Gemini client if API key is provided
gemini_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

# 2. Configure logging to see what the bot is doing in the console
logging.basicConfig(level=logging.INFO)

# 3. Initialize bot and dispatcher
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# 4. FSM (Finite State Machine) states
class AddWordStates(StatesGroup):
    waiting_for_spanish = State()
    waiting_for_translation = State()

class PracticeStates(StatesGroup):
    practicing = State()

class SuggestWordsStates(StatesGroup):
    waiting_for_topic = State()

# 5. Keyboard layouts
def get_main_keyboard() -> ReplyKeyboardMarkup:
    """Returns the main menu keyboard."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📚 My Words"), KeyboardButton(text="➕ Add Word")],
            [KeyboardButton(text="✨ Add Starter Words"), KeyboardButton(text="🗑️ Delete Word")],
            [KeyboardButton(text="🎯 Practice"), KeyboardButton(text="🤖 Suggest words")],
            [KeyboardButton(text="👤 My Profile")],
        ],
        resize_keyboard=True,
    )

def get_cancel_keyboard() -> ReplyKeyboardMarkup:
    """Returns a simple cancel button during input."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Cancel")]],
        resize_keyboard=True,
    )

def normalize(text: str) -> str:
    """Normalizes text by lowercasing and collapsing multiple spaces."""
    if not text:
        return ""
    return " ".join(text.strip().lower().split())

# 6. /start and /help command handler
@dp.message(Command("start"))
@dp.message(Command("help"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    database.init_db()
    welcome_text = (
        "🦊 *Welcome to Word Fox!*\n\n"
        "I am your Spanish vocabulary companion. I'll help you store, manage, practice, and discover new words while tracking your streak and mistakes!\n\n"
        "Here is what you can do:\n"
        "• 📚 *My Words* — View your saved vocabulary list\n"
        "• ➕ *Add Word* — Save a new Spanish word and its translation\n"
        "• ✨ *Add Starter Words* — Add 15 common Spanish words instantly\n"
        "• 🗑️ *Delete Word* — Remove a word from your list\n"
        "• 🎯 *Practice* — Quiz yourself (most missed words prioritized)\n"
        "• 🤖 *Suggest words* — Get AI-powered word suggestions by topic\n"
        "• 👤 *My Profile* — View your streak and hardest words\n\n"
        "Choose an option below to get started:"
    )
    await message.answer(welcome_text, parse_mode="Markdown", reply_markup=get_main_keyboard())

# 7. Cancel handler
@dp.message(Command("cancel"))
@dp.message(F.text == "❌ Cancel")
async def cancel_handler(message: types.Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state is not None:
        await state.clear()
        await message.answer("Action cancelled.", reply_markup=get_main_keyboard())
    else:
        await message.answer("Nothing to cancel.", reply_markup=get_main_keyboard())

# 8. View vocabulary list
@dp.message(F.text == "📚 My Words")
async def list_words_handler(message: types.Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    words = database.get_words(user_id)

    if not words:
        await message.answer(
            "📭 Your word list is empty!\n\n"
            "Click *➕ Add Word* to add your own, or *✨ Add Starter Words* to load 15 common words.",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard(),
        )
        return

    response = "📚 *Your Spanish Vocabulary:*\n\n"
    for idx, (word_id, spanish, translation, mistakes) in enumerate(words, 1):
        mistake_info = f" (⚠️ {mistakes} mistakes)" if mistakes > 0 else ""
        response += f"{idx}. 🇪🇸 *{spanish}* — 🇬🇧 {translation}{mistake_info}\n"

    await message.answer(response, parse_mode="Markdown", reply_markup=get_main_keyboard())

# 9. Add a word (Step 1: Ask for Spanish word)
@dp.message(F.text == "➕ Add Word")
async def start_add_word(message: types.Message, state: FSMContext):
    await state.set_state(AddWordStates.waiting_for_spanish)
    await message.answer(
        "🇪🇸 Please enter the *Spanish word* you want to add:\n\n"
        "_(Or click ❌ Cancel to abort)_",
        parse_mode="Markdown",
        reply_markup=get_cancel_keyboard(),
    )

@dp.message(AddWordStates.waiting_for_spanish)
async def process_spanish_word(message: types.Message, state: FSMContext):
    if not message.text:
        await message.answer("Please send a valid text word (or click ❌ Cancel).", reply_markup=get_cancel_keyboard())
        return

    spanish_word = message.text.strip()
    await state.update_data(spanish=spanish_word)
    await state.set_state(AddWordStates.waiting_for_translation)
    await message.answer(
        f"🇬🇧 Great! Now enter the *English translation* for *{spanish_word}*:",
        parse_mode="Markdown",
        reply_markup=get_cancel_keyboard(),
    )

@dp.message(AddWordStates.waiting_for_translation)
async def process_translation(message: types.Message, state: FSMContext):
    if not message.text:
        await message.answer("Please send a valid text translation (or click ❌ Cancel).", reply_markup=get_cancel_keyboard())
        return

    user_data = await state.get_data()
    spanish_word = user_data["spanish"]
    translation = message.text.strip()

    user_id = message.from_user.id
    database.add_word(user_id, spanish_word, translation)
    await state.clear()

    await message.answer(
        f"✅ Added successfully!\n\n🇪🇸 *{spanish_word}* — 🇬🇧 *{translation}*",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard(),
    )

# 10. Add 15 starter words
@dp.message(F.text == "✨ Add Starter Words")
async def add_starters_handler(message: types.Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    added_count = database.add_starter_words(user_id)

    if added_count > 0:
        await message.answer(
            f"✨ Added {added_count} starter words to your list!\n"
            "Click *📚 My Words* to view them.",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard(),
        )
    else:
        await message.answer(
            "✨ You already have all 15 starter words in your list!",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard(),
        )

# 11. Delete a word
@dp.message(F.text == "🗑️ Delete Word")
async def start_delete_word(message: types.Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    words = database.get_words(user_id)

    if not words:
        await message.answer(
            "📭 You don't have any words to delete!",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard(),
        )
        return

    keyboard_builder = []
    for word_id, spanish, translation, mistakes in words:
        keyboard_builder.append([
            InlineKeyboardButton(
                text=f"❌ {spanish} — {translation}",
                callback_data=f"del_{word_id}",
            )
        ])
    keyboard_builder.append([
        InlineKeyboardButton(text="⬅️ Back", callback_data="del_close")
    ])

    inline_kb = InlineKeyboardMarkup(inline_keyboard=keyboard_builder)
    await message.answer("🗑️ Tap a word to delete it from your list:", reply_markup=inline_kb)

@dp.callback_query(F.data.startswith("del_"))
async def process_delete_callback(callback: types.CallbackQuery):
    if callback.data == "del_close":
        await callback.message.delete()
        await callback.answer()
        return

    word_id = int(callback.data.split("_")[1])
    user_id = callback.from_user.id

    database.delete_word(word_id, user_id)

    await callback.answer("Word deleted!")
    await callback.message.edit_text("✅ Word removed from your list.")

# 12. Practice mode (prioritizes most missed words)
@dp.message(F.text == "🎯 Practice")
async def start_practice(message: types.Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    words = database.get_practice_words(user_id)

    if not words:
        await message.answer(
            "📭 Your word list is empty!\n\n"
            "Add some words or click *✨ Add Starter Words* before practicing.",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard(),
        )
        return

    selected_words = words[:5]

    await state.set_state(PracticeStates.practicing)
    await state.update_data(
        words=selected_words,
        index=0,
        score=0
    )

    first_word = selected_words[0]
    total = len(selected_words)

    await message.answer(
        f"🎯 *Practice Started!* (Question 1/{total})\n"
        f"_(Most missed words are shown first)_\n\n"
        f"What is the English translation for: 🇪🇸 *{first_word[1]}*?",
        parse_mode="Markdown",
        reply_markup=get_cancel_keyboard(),
    )

@dp.message(PracticeStates.practicing)
async def process_practice_answer(message: types.Message, state: FSMContext):
    if not message.text:
        await message.answer("Please type your answer as text (or click ❌ Cancel).", reply_markup=get_cancel_keyboard())
        return

    if message.text == "❌ Cancel":
        await state.clear()
        await message.answer("Practice cancelled.", reply_markup=get_main_keyboard())
        return

    user_data = await state.get_data()
    words = user_data["words"]
    index = user_data["index"]
    score = user_data["score"]

    current_word = words[index]
    word_id = current_word[0]
    correct_translation = current_word[2]

    is_correct = (normalize(message.text) == normalize(correct_translation))

    if is_correct:
        score += 1
        feedback = f"✅ Correct! 🇪🇸 *{current_word[1]}* = 🇬🇧 *{correct_translation}*"
    else:
        database.increment_mistake(word_id)
        feedback = f"❌ Incorrect. 🇪🇸 *{current_word[1]}* = 🇬🇧 *{correct_translation}*"

    index += 1

    if index < len(words):
        await state.update_data(index=index, score=score)
        next_word = words[index]
        total = len(words)

        await message.answer(
            f"{feedback}\n\n"
            f"🎯 (Question {index + 1}/{total})\n"
            f"What is the English translation for: 🇪🇸 *{next_word[1]}*?",
            parse_mode="Markdown",
            reply_markup=get_cancel_keyboard(),
        )
    else:
        await state.clear()
        user_id = message.from_user.id
        streak = database.record_practice_session(user_id)
        total = len(words)
        
        await message.answer(
            f"{feedback}\n\n"
            f"🎉 *Practice Complete!*\n"
            f"Your score: **{score}/{total}**\n"
            f"🔥 Current Streak: **{streak} day(s)** 🦊",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard(),
        )

# 13. My Profile handler
@dp.message(F.text == "👤 My Profile")
async def profile_handler(message: types.Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    streak, hardest_words = database.get_user_stats(user_id)

    response = f"👤 *Your Learning Profile*\n\n"
    response += f"🔥 Learning Streak: **{streak} day(s)**\n\n"
    
    if hardest_words:
        response += f"⚠️ *Top 3 Hardest Words:*\n"
        for idx, (spanish, translation, mistakes) in enumerate(hardest_words, 1):
            response += f"{idx}. 🇪🇸 *{spanish}* — 🇬🇧 {translation} _({mistakes} mistakes)_\n"
    else:
        response += f"🌟 You have no recorded mistakes yet! Great job!"

    await message.answer(response, parse_mode="Markdown", reply_markup=get_main_keyboard())

# 14. Suggest words mode (Google Gemini AI)
@dp.message(F.text == "🤖 Suggest words")
async def start_suggest_words(message: types.Message, state: FSMContext):
    await state.clear()
    
    if not gemini_client:
        await message.answer(
            "⚠️ Gemini API key is not configured in your `.env` file.\n"
            "Please add `GEMINI_API_KEY=your_key` to your `.env` file.",
            reply_markup=get_main_keyboard()
        )
        return

    await state.set_state(SuggestWordsStates.waiting_for_topic)
    await message.answer(
        "🤖 What topic would you like Spanish word suggestions for?\n"
        "_(e.g., travel, food, animals, sports, business)_\n\n"
        "_(Or click ❌ Cancel)_",
        parse_mode="Markdown",
        reply_markup=get_cancel_keyboard(),
    )

@dp.message(SuggestWordsStates.waiting_for_topic)
async def process_suggest_topic(message: types.Message, state: FSMContext):
    if not message.text:
        await message.answer("Please type a topic name (or click ❌ Cancel).", reply_markup=get_cancel_keyboard())
        return

    if message.text == "❌ Cancel":
        await state.clear()
        await message.answer("Suggestion cancelled.", reply_markup=get_main_keyboard())
        return

    topic = message.text.strip()
    
    loading_msg = await message.answer("🤖 Thinking of great words for you...", reply_markup=get_main_keyboard())

    try:
        prompt = (
            f"Generate exactly 5 common Spanish words and their English translations related to the topic '{topic}'. "
            f"Format each line strictly as: SpanishWord|EnglishTranslation. "
            f"Example: Avión|Airplane\n"
            f"Do not include any numbering, markdown, or extra text."
        )

        response = gemini_client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
        )

        text_output = response.text.strip()
        lines = text_output.split("\n")
        
        suggested_words = []
        for line in lines:
            parts = line.split("|")
            if len(parts) == 2:
                spanish = parts[0].strip()
                translation = parts[1].strip()
                suggested_words.append((spanish, translation))

        if not suggested_words:
            for line in lines:
                if "-" in line:
                    sub = line.split("-")
                    if len(sub) == 2:
                        suggested_words.append((sub[0].strip(), sub[1].strip()))

        if not suggested_words:
            await bot.edit_message_text(
                chat_id=message.chat.id,
                message_id=loading_msg.message_id,
                text="⚠️ Could not parse suggestions from Gemini. Please try another topic."
            )
            await state.clear()
            return

        await state.update_data(suggested_words=suggested_words)
        await state.set_state(SuggestWordsStates.waiting_for_topic)

        response_text = f"🤖 *AI Word Suggestions for '{topic}':*\n\nTap buttons below to save words to your vocabulary list:\n\n"
        for idx, (spanish, translation) in enumerate(suggested_words, 1):
            response_text += f"{idx}. 🇪🇸 *{spanish}* — 🇬🇧 {translation}\n"

        keyboard_builder = []
        for idx, (spanish, translation) in enumerate(suggested_words):
            keyboard_builder.append([
                InlineKeyboardButton(
                    text=f"➕ Save: {spanish} ({translation})",
                    callback_data=f"sug_save_{idx}"
                )
            ])
        keyboard_builder.append([
            InlineKeyboardButton(text="➕ Save All", callback_data="sug_save_all"),
            InlineKeyboardButton(text="🏁 Done", callback_data="sug_done")
        ])

        inline_kb = InlineKeyboardMarkup(inline_keyboard=keyboard_builder)

        await bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=loading_msg.message_id,
            text=response_text,
            parse_mode="Markdown",
            reply_markup=inline_kb
        )

    except Exception as e:
        logging.error(f"Gemini API error: {e}")
        await bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=loading_msg.message_id,
            text="⚠️ An error occurred while communicating with Gemini API. Please check your API key."
        )
        await state.clear()

@dp.callback_query(F.data.startswith("sug_"))
async def process_suggestion_callback(callback: types.CallbackQuery, state: FSMContext):
    data = callback.data
    user_data = await state.get_data()
    suggested_words = user_data.get("suggested_words", [])
    user_id = callback.from_user.id

    if data == "sug_done":
        await state.clear()
        await callback.message.edit_text("✅ Suggestion session finished. Keep learning with Word Fox! 🦊")
        await callback.answer()
        return

    if data == "sug_save_all":
        if not suggested_words:
            await callback.answer("No words found to save.")
            return
        
        saved_count = 0
        existing = {w[1].lower() for w in database.get_words(user_id)}
        for spanish, translation in suggested_words:
            if spanish.lower() not in existing:
                database.add_word(user_id, spanish, translation)
                saved_count += 1

        await callback.answer(f"Saved {saved_count} words!")
        await callback.message.edit_text(f"✅ Saved all suggested words to your vocabulary list! 📚\n\nClick /start to return to the main menu.")
        await state.clear()
        return

    if data.startswith("sug_save_"):
        try:
            idx = int(data.split("_")[2])
            if idx < len(suggested_words):
                spanish, translation = suggested_words[idx]
                database.add_word(user_id, spanish, translation)
                await callback.answer(f"Saved: {spanish}!")
                
                reply_markup = callback.message.reply_markup
                for row in reply_markup.inline_keyboard:
                    for button in row:
                        if button.callback_data == data:
                            button.text = f"✅ Saved: {spanish} ({translation})"
                            button.callback_data = "sug_already_saved"
                
                await callback.message.edit_reply_markup(reply_markup=reply_markup)
            else:
                await callback.answer("Word index out of range.")
        except Exception as e:
            logging.error(f"Save callback error: {e}")
            await callback.answer("Could not save word.")

# 15. Main function to start the bot
async def main():
    database.init_db()
    print("🦊 Word Fox is running! Press Ctrl+C in terminal to stop.")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
