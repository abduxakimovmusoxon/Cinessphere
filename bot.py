import telebot
import time
import re
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# ================= CONFIG =================
TOKEN = "8424973817:AAFheoKTmZXWSqy3GvLNro_4ryfZAmxqFrA"

ADMINS = [1945305616, 8243076474]

FORCE_CHANNEL = "@Cinessphere"

bot = telebot.TeleBot(TOKEN, parse_mode="HTML")

movies = {}
users = set()
last_request = {}

# ================= TEXT FILTER =================
def clean_text(text):
    if not text:
        return ""

    text = text.lower().strip()

    text = re.sub(r'\b(19|20)\d{2}\b', '', text)
    text = re.sub(r'[^a-z0-9 ]', '', text)
    text = re.sub(r'\s+', ' ', text)

    return text.strip()

# ================= LOAD DATABASE =================
def load_db():
    try:
        with open("database.txt","r",encoding="utf-8") as f:
            for line in f:
                name, chat_id, msg_id = line.strip().split("|")
                movies[name] = (int(chat_id), int(msg_id))
    except:
        pass

load_db()

# ================= FORCE JOIN CHECK =================
def check_force_join(user_id):
    try:
        member = bot.get_chat_member(FORCE_CHANNEL, user_id)
        return member.status in ["member","administrator","creator"]
    except:
        return False

# ================= USERS TRACKING =================
def add_user(user_id):
    if user_id not in users:
        users.add(user_id)
        with open("users.txt","a") as f:
            f.write(str(user_id)+"\n")

# ================= AUTO DATABASE =================
@bot.channel_post_handler(content_types=['video','document'])
def auto_save(message):

    if not message.caption:
        return

    name = clean_text(message.caption)

    movies[name] = (message.chat.id, message.message_id)

    with open("database.txt","a",encoding="utf-8") as f:
        f.write(f"{name}|{message.chat.id}|{message.message_id}\n")

# ================= BROADCAST =================
@bot.message_handler(commands=['broadcast'])
def broadcast(message):

    if message.from_user.id not in ADMINS:
        return

    text = message.text.replace("/broadcast ","")

    for user in users:
        try:
            bot.send_message(user,text)
        except:
            pass

    bot.reply_to(message,"✅ Broadcast sent")

# ================= STATISTICS =================
@bot.message_handler(commands=['stats'])
def stats(message):

    if message.from_user.id in ADMINS:
        bot.reply_to(
            message,
            f"👥 Users: {len(users)}\n🎬 Movies: {len(movies)}"
        )

# ================= SEARCH ENGINE =================
@bot.message_handler(content_types=['text'])
def search_movie(message):

    user_id = message.from_user.id

    # Admin ignore
    if user_id in ADMINS:
        return

    add_user(user_id)

    # Force join check
    if not check_force_join(user_id):
        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton("📢 Join Channel", url=f"https://t.me/{FORCE_CHANNEL[1:]}")
        )

        bot.reply_to(
            message,
            "❗ Please join channel to use bot",
            reply_markup=markup
        )
        return

    text = clean_text(message.text)

    if not text:
        return

    # Anti spam
    if user_id in last_request:
        if time.time() - last_request[user_id] < 2:
            return

    last_request[user_id] = time.time()

    searching = bot.reply_to(message,"Searching...")

    # EXACT MATCH SEARCH
    if text in movies:

        chat_id, msg_id = movies[text]

        bot.forward_message(
            message.chat.id,
            chat_id,
            msg_id
        )

        bot.delete_message(message.chat.id, searching.message_id)

        return

    # PART SEARCH (avatar 1, avatar 2)
    parts = [name for name in movies if name.startswith(text+" ")]

    if parts:
        markup = InlineKeyboardMarkup()

        for p in parts:
            markup.add(InlineKeyboardButton(p, callback_data=p))

        bot.edit_message_text(
            "Available parts:",
            message.chat.id,
            searching.message_id,
            reply_markup=markup
        )

        return

# ================= CALLBACK =================
@bot.callback_query_handler(func=lambda call: True)
def callback(call):

    text = call.data

    if text in movies:

        chat_id, msg_id = movies[text]

        bot.send_message(call.message.chat.id,"🎬 Sending movie...")

        bot.forward_message(
            call.message.chat.id,
            chat_id,
            msg_id
        )

# ================= CRASH PROTECTION LOOP =================
while True:
    try:
        bot.polling(none_stop=True, timeout=60)
    except:
        time.sleep(5)
