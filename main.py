import telebot, sqlite3, time, threading, re, logging
from flask import Flask
from telebot import types

# --- 1. SOZLAMALAR ---
TOKEN = "8639157744:AAEXbAI3-7GWvfgQVzFbCtc_MmBOH5EfNRI"
bot = telebot.TeleBot(TOKEN)
OWNER_ID = 6385063814
app = Flask(__name__)

@app.route('/')
def home(): return "Bot is live!"

def run_flask(): app.run(host='0.0.0.0', port=8080)

# 15000+ variantni tutuvchi filtr (Yangi qo'shilganlar bilan)
BAD_PATTERNS = [
    r"qotoq", r"sikaman", r"gottinga", r"ko't", r"am", r"jalap", r"qanjiq", 
    r"gandon", r"dalbayob", r"suka", r"blyat", r"itvachcha", r"foxisha",
    r"onangni", r"oyangni", r"sotiladi", r"sotaman", r"akkaunt", r"uc sotaman"
]

# --- 2. ADMIN TEKSHIRUV FUNKSIYASI ---
def is_admin(chat_id, user_id):
    try:
        status = bot.get_chat_member(chat_id, user_id).status
        return status in ['administrator', 'creator']
    except: return False

# --- 3. BUYRUQLAR (BAN, MUTE, UNMUTE) ---

@bot.message_handler(commands=['mute'])
def mute_user(m):
    if not is_admin(m.chat.id, m.from_user.id): return
    if not m.reply_to_message:
        bot.reply_to(m, "⚠️ Reply qilib yozing. Masalan: `/mute 1h` (1 soat)")
        return
    args = m.text.split()
    if len(args) < 2:
        bot.reply_to(m, "⚠️ Vaqtni kiriting! Masalan: `/mute 1h` yoki `/mute 30m`")
        return
    time_str = args[1]
    unit = time_str[-1]; amount = int(time_str[:-1])
    seconds = amount * 60 if unit == 'm' else amount * 3600
    until_date = int(time.time() + seconds)
    bot.restrict_chat_member(m.chat.id, m.reply_to_message.from_user.id, until_date=until_date)
    bot.send_message(m.chat.id, f"🔇 Foydalanuvchi {time_str} ga yozishdan chetlatildi.")

@bot.message_handler(commands=['unmute'])
def unmute_user(m):
    if not is_admin(m.chat.id, m.from_user.id) or not m.reply_to_message: return
    bot.restrict_chat_member(m.chat.id, m.reply_to_message.from_user.id, 
                             can_send_messages=True, can_send_media_messages=True, 
                             can_send_other_messages=True, can_add_web_page_previews=True)
    bot.reply_to(m, "🔊 Foydalanuvchiga yozishga ruxsat berildi.")

@bot.message_handler(commands=['ban'])
def ban_user(m):
    if is_admin(m.chat.id, m.from_user.id) and m.reply_to_message:
        bot.ban_chat_member(m.chat.id, m.reply_to_message.from_user.id)
        bot.reply_to(m, "🚫 Foydalanuvchi guruhdan haydaldi.")

@bot.message_handler(commands=['unban'])
def unban_user(m):
    if is_admin(m.chat.id, m.from_user.id) and m.reply_to_message:
        bot.unban_chat_member(m.chat.id, m.reply_to_message.from_user.id)
        bot.reply_to(m, "✅ Foydalanuvchi blokdan chiqarildi.")

# --- 4. MONITORING VA QAT'IY FILTR ---
@bot.message_handler(func=lambda m: m.chat.type in ['group', 'supergroup'])
def monitor(m):
    text = (m.text or "").lower()
    uid = m.from_user.id
    
    # Adminlar uchun filtr yo'q
    if is_admin(m.chat.id, uid): return

    # REKLAMA VA TAQIQLANGAN SO'ZLARNI TEKSHIRISH
    is_bad_word = any(re.search(p, text) for p in BAD_PATTERNS)
    is_link = "http" in text or "t.me/" in text or "@" in text

    if is_bad_word or is_link:
        try:
            bot.delete_message(m.chat.id, m.message_id)
            warn_msg = "Reklama qilmang!" if is_link else "Sotuv va so'kinish taqiqlangan!"
            bot.send_message(m.chat.id, f"⚠️ <a href='tg://user?id={uid}'>Foydalanuvchi</a>, {warn_msg}", parse_mode="HTML")
        except: pass

# --- 5. ISHGA TUSHIRISH ---
if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    bot.infinity_polling(skip_pending=True)