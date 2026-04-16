import sqlite3
from datetime import datetime
from telegram import Update
from telegram.ext import Application, MessageHandler, CommandHandler, ContextTypes, filters

TOKEN = "8285832777:AAF53RCoxrieBhElCSXkR1e4YvjPB8u82uw"
DB = "mesai.db"

# ---------------- DB ----------------
def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        username TEXT,
        start_time TEXT,
        end_time TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS breaks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        start_time TEXT,
        end_time TEXT
    )
    """)

    conn.commit()
    conn.close()

def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def parse(t):
    return datetime.strptime(t, "%Y-%m-%d %H:%M:%S")

def minutes(a, b):
    return int((parse(b) - parse(a)).total_seconds() / 60)

# ---------------- MESSAGE ----------------
async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.lower()
    user = update.message.from_user

    conn = sqlite3.connect(DB)
    c = conn.cursor()

    # GİRİŞ
    if "giriş" in text:
        c.execute("INSERT INTO sessions(user_id, username, start_time) VALUES (?,?,?)",
                  (user.id, user.username or user.first_name, now()))
        conn.commit()
        await update.message.reply_text("👋 Mesain başladı, başarılar!")

    # ÇIKIŞ
    elif "çıkış" in text:
        c.execute("""
        SELECT id FROM sessions
        WHERE user_id=? AND end_time IS NULL
        ORDER BY id DESC LIMIT 1
        """, (user.id,))
        row = c.fetchone()

        if row:
            c.execute("UPDATE sessions SET end_time=? WHERE id=?", (now(), row[0]))
            conn.commit()

        await update.message.reply_text("🧘 Günün bitti, iyi dinlenmeler!")

    # MOLA
    elif "mola" in text:
        c.execute("INSERT INTO breaks(user_id, start_time) VALUES (?,?)",
                  (user.id, now()))
        conn.commit()
        await update.message.reply_text("☕ Mola başladı!")

    # MOLA BİTİR (+ veya .)
    elif "+" in text or "." in text:
        c.execute("""
        SELECT id FROM breaks
        WHERE user_id=? AND end_time IS NULL
        ORDER BY id DESC LIMIT 1
        """, (user.id,))
        row = c.fetchone()

        if row:
            c.execute("UPDATE breaks SET end_time=? WHERE id=?", (now(), row[0]))
            conn.commit()

        await update.message.reply_text("🚀 Mola bitti, devam!")

    conn.close()

# ---------------- /mesai ----------------
async def mesai(update: Update, context: ContextTypes.DEFAULT_TYPE):
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
    SELECT username, start_time
    FROM sessions
    WHERE end_time IS NULL
    """)

    rows = c.fetchall()

    if not rows:
        await update.message.reply_text("📌 Şu an mesaide kimse yok.")
        return

    msg = "📌 AKTİF MESAİ:\n\n"
    for r in rows:
        msg += f"👤 @{r[0]} | 🟢 {r[1]}\n"

    await update.message.reply_text(msg)

# ---------------- /rapor ----------------
async def rapor(update: Update, context: ContextTypes.DEFAULT_TYPE):
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
    SELECT user_id, username, start_time, end_time
    FROM sessions
    WHERE DATE(start_time)=DATE('now')
    """)

    sessions = c.fetchall()

    if not sessions:
        await update.message.reply_text("📊 Bugün veri yok.")
        return

    msg = "📊 GÜN SONU RAPORU\n\n"

    total_work_all = 0
    total_break_all = 0

    for s in sessions:
        user_id, username, start, end = s

        msg += f"👤 @{username}\n"
        msg += f"🟢 Giriş: {start}\n"

        if end:
            work = minutes(start, end)
            total_work_all += work
            msg += f"🔴 Çıkış: {end}\n"
            msg += f"⏱ Çalışma: {work} dk\n"
        else:
            msg += f"🔴 Hâlâ çalışıyor\n"

        # mola hesap
        c.execute("""
        SELECT start_time, end_time
        FROM breaks
        WHERE user_id=? AND DATE(start_time)=DATE('now') AND end_time IS NOT NULL
        """, (user_id,))

        breaks = c.fetchall()

        break_total = 0
        for b in breaks:
            break_total += minutes(b[0], b[1])

        total_break_all += break_total

        msg += f"☕ Mola: {break_total} dk\n\n"

    msg += "---------------------\n"
    msg += f"🧮 TOPLAM ÇALIŞMA: {total_work_all} dk\n"
    msg += f"☕ TOPLAM MOLA: {total_break_all} dk\n"

    await update.message.reply_text(msg)

# ---------------- START ----------------
def main():
    init_db()

    app = Application.builder().token(TOKEN).build()

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle))
    app.add_handler(CommandHandler("mesai", mesai))
    app.add_handler(CommandHandler("rapor", rapor))

    print("Bot çalışıyor...")
    app.run_polling()

if __name__ == "__main__":
    main()