import sqlite3
import datetime

DB_NAME = "words.db"

def get_connection():
    return sqlite3.connect(DB_NAME)

def init_db():
    """Initializes the SQLite database and tables if they don't exist."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Words table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS words (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            spanish TEXT NOT NULL,
            translation TEXT NOT NULL,
            mistakes INTEGER DEFAULT 0
        )
    """)
    
    # Ensure mistakes column exists if table was created previously without it
    try:
        cursor.execute("ALTER TABLE words ADD COLUMN mistakes INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass # Column already exists

    # User stats table for streaks
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_stats (
            user_id INTEGER PRIMARY KEY,
            streak INTEGER DEFAULT 0,
            last_practice_date TEXT
        )
    """)
    
    conn.commit()
    conn.close()

def add_word(user_id: int, spanish: str, translation: str):
    """Adds a new word pair for a specific user."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO words (user_id, spanish, translation, mistakes) VALUES (?, ?, ?, 0)",
        (user_id, spanish.strip(), translation.strip())
    )
    conn.commit()
    conn.close()

def get_words(user_id: int):
    """Retrieves all saved words for a specific user."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, spanish, translation, mistakes FROM words WHERE user_id = ? ORDER BY id DESC",
        (user_id,)
    )
    words = cursor.fetchall()
    conn.close()
    return words

def delete_word(word_id: int, user_id: int):
    """Deletes a specific word by its ID for a user."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM words WHERE id = ? AND user_id = ?",
        (word_id, user_id)
    )
    conn.commit()
    conn.close()

def add_starter_words(user_id: int):
    """Adds 15 common Spanish words for the user."""
    starter_list = [
        ("Hola", "Hello"),
        ("Gracias", "Thank you"),
        ("Por favor", "Please"),
        ("Buenos días", "Good morning"),
        ("Adiós", "Goodbye"),
        ("Sí", "Yes"),
        ("No", "No"),
        ("Amigo", "Friend"),
        ("Agua", "Water"),
        ("Comida", "Food"),
        ("Casa", "House"),
        ("Libro", "Book"),
        ("Gato", "Cat"),
        ("Perro", "Dog"),
        ("Familia", "Family")
    ]
    
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT spanish FROM words WHERE user_id = ?", (user_id,))
    existing = {row[0].lower() for row in cursor.fetchall()}
    
    added_count = 0
    for spanish, translation in starter_list:
        if spanish.lower() not in existing:
            cursor.execute(
                "INSERT INTO words (user_id, spanish, translation, mistakes) VALUES (?, ?, ?, 0)",
                (user_id, spanish, translation)
            )
            added_count += 1
            
    conn.commit()
    conn.close()
    return added_count

def increment_mistake(word_id: int):
    """Increments the mistake counter for a specific word."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE words SET mistakes = mistakes + 1 WHERE id = ?",
        (word_id,)
    )
    conn.commit()
    conn.close()

def get_practice_words(user_id: int):
    """Retrieves words for practice, ordered by most mistakes first."""
    conn = get_connection()
    cursor = conn.cursor()
    # Order by mistakes descending, then randomize among equals or by id
    cursor.execute(
        "SELECT id, spanish, translation, mistakes FROM words WHERE user_id = ? ORDER BY mistakes DESC, id ASC",
        (user_id,)
    )
    words = cursor.fetchall()
    conn.close()
    return words

def record_practice_session(user_id: int) -> int:
    """Updates user practice streak and returns the current streak."""
    today = datetime.date.today()
    yesterday = today - datetime.timedelta(days=1)
    
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT streak, last_practice_date FROM user_stats WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    
    streak = 1
    if row:
        current_streak, last_date_str = row
        if last_date_str:
            last_date = datetime.date.fromisoformat(last_date_str)
            if last_date == today:
                # Already practiced today, keep streak
                streak = current_streak
            elif last_date == yesterday:
                # Practiced yesterday, increment streak
                streak = current_streak + 1
            else:
                # Streak broken, reset to 1
                streak = 1
        else:
            streak = 1
        cursor.execute(
            "UPDATE user_stats SET streak = ?, last_practice_date = ? WHERE user_id = ?",
            (streak, today.isoformat(), user_id)
        )
    else:
        cursor.execute(
            "INSERT INTO user_stats (user_id, streak, last_practice_date) VALUES (?, ?, ?)",
            (user_id, 1, today.isoformat())
        )
        streak = 1
        
    conn.commit()
    conn.close()
    return streak

def get_user_stats(user_id: int):
    """Returns streak and top 3 hardest words (most mistakes) for a user."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Get streak
    cursor.execute("SELECT streak FROM user_stats WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    streak = row[0] if row else 0
    
    # Get top 3 hardest words
    cursor.execute(
        "SELECT spanish, translation, mistakes FROM words WHERE user_id = ? AND mistakes > 0 ORDER BY mistakes DESC LIMIT 3",
        (user_id,)
    )
    hardest = cursor.fetchall()
    
    conn.close()
    return streak, hardest
