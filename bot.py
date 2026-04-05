import os
import sqlite3
from telegram import Update, Poll
from telegram.ext import ApplicationBuilder, CommandHandler, PollAnswerHandler, ContextTypes

TOKEN = os.getenv("BOT_TOKEN")

conn = sqlite3.connect("quiz.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    name TEXT,
    score INTEGER DEFAULT 0
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT,
    a TEXT,
    b TEXT,
    c TEXT,
    d TEXT,
    correct INTEGER
)
""")

conn.commit()

# Add sample question
cursor.execute("SELECT COUNT(*) FROM questions")
if cursor.fetchone()[0] == 0:
    cursor.execute("""
    INSERT INTO questions (question,a,b,c,d,correct)
    VALUES ("Jharkhand ki rajdhani kya hai?","Ranchi","Dhanbad","Bokaro","Jamshedpur",0)
    """)
    conn.commit()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    cursor.execute("INSERT OR IGNORE INTO users VALUES (?, ?, 0)", (user.id, user.first_name))
    conn.commit()
    await update.message.reply_text("🎯 Welcome! Type /quiz")

def get_q():
    cursor.execute("SELECT * FROM questions ORDER BY RANDOM() LIMIT 1")
    return cursor.fetchone()

async def quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = get_q()
    context.user_data["correct"] = q[6]

    await context.bot.send_poll(
        chat_id=update.effective_chat.id,
        question=q[1],
        options=[q[2], q[3], q[4], q[5]],
        type=Poll.QUIZ,
        correct_option_id=q[6],
        is_anonymous=False
    )

async def answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ans = update.poll_answer
    user_id = ans.user.id

    if ans.option_ids[0] == context.user_data.get("correct", -1):
        cursor.execute("UPDATE users SET score = score + 2 WHERE user_id=?", (user_id,))
        conn.commit()

async def leaderboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cursor.execute("SELECT name, score FROM users ORDER BY score DESC LIMIT 10")
    rows = cursor.fetchall()

    msg = "🏆 Leaderboard:\n\n"
    for i, r in enumerate(rows):
        msg += f"{i+1}. {r[0]} - {r[1]} pts\n"

    await update.message.reply_text(msg)

app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("quiz", quiz))
app.add_handler(CommandHandler("leaderboard", leaderboard))
app.add_handler(PollAnswerHandler(answer))

app.run_polling()