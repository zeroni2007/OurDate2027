import os
import requests
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
OWNER_CHAT_ID = os.getenv("OWNER_CHAT_ID")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")


def telegram_send(text):
    if not BOT_TOKEN or not OWNER_CHAT_ID:
        return False

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    try:
        response = requests.post(
            url,
            json={"chat_id": OWNER_CHAT_ID, "text": text},
            timeout=15
        )
        return response.ok
    except requests.RequestException:
        return False


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/submit", methods=["POST"])
def submit():
    data = request.get_json(silent=True) or {}

    date = data.get("date", "")
    place = data.get("place", "")
    food = data.get("food", "")
    mood = data.get("mood", "")
    note = data.get("note", "")
    answer = data.get("answer", "")

    message = (
        "💌 Новое сообщение от OurDate2027!\n\n"
        f"Ответ: {answer}\n"
        f"Дата: {date}\n"
        f"Место: {place}\n"
        f"Еда: {food}\n"
        f"Настроение: {mood}\n"
        f"Пожелание: {note or 'Не указано'}"
    )

    if not telegram_send(message):
        return jsonify({"ok": False, "error": "Не удалось отправить сообщение"}), 500

    return jsonify({"ok": True})


@app.route("/telegram-webhook", methods=["POST"])
def telegram_webhook():
    if not WEBHOOK_SECRET:
        return "Not configured", 403

    if request.headers.get("X-Telegram-Bot-Api-Secret-Token") != WEBHOOK_SECRET:
        return "Forbidden", 403

    update = request.get_json(silent=True) or {}
    message = update.get("message", {})
    chat = message.get("chat", {})
    text = message.get("text", "")

    if text == "/start" and chat.get("id"):
        telegram_send_to_chat(
            chat["id"],
            f"Бот подключён! Твой Telegram ID: {chat['id']}"
        )

    return "OK"


def telegram_send_to_chat(chat_id, text):
    if not BOT_TOKEN:
        return

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    try:
        requests.post(
            url,
            json={"chat_id": chat_id, "text": text},
            timeout=15
        )
    except requests.RequestException:
        pass
