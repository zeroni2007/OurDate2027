import os
import requests
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
OWNER_CHAT_ID = os.getenv("OWNER_CHAT_ID")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
RENDER_URL = os.getenv("RENDER_EXTERNAL_URL")

webhook_configured = False


def telegram_send_to_chat(chat_id, text):
    if not BOT_TOKEN:
        return

    try:
        requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            json={"chat_id": chat_id, "text": text},
            timeout=15
        )
    except requests.RequestException:
        pass


def setup_webhook():
    global webhook_configured

    if webhook_configured:
        return

    if BOT_TOKEN and WEBHOOK_SECRET and RENDER_URL:
        try:
            response = requests.post(
                f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook",
                json={
                    "url": RENDER_URL.rstrip("/") + "/telegram-webhook",
                    "secret_token": WEBHOOK_SECRET
                },
                timeout=15
            )
            if response.ok and response.json().get("ok"):
                webhook_configured = True
        except requests.RequestException:
            pass


@app.route("/")
def home():
    setup_webhook()
    return render_template("index.html")


@app.route("/api/submit", methods=["POST"])
def submit():
    data = request.get_json(silent=True) or {}

    message = (
        "💌 Новое сообщение от OurDate2027!\n\n"
        f"Ответ: {data.get('answer', '')}\n"
        f"Дата: {data.get('date', '')}\n"
        f"Место: {data.get('place', '')}\n"
        f"Еда: {data.get('food', '')}\n"
        f"Настроение: {data.get('mood', '')}\n"
        f"Пожелание: {data.get('note', '') or 'Не указано'}"
    )

    if not BOT_TOKEN or not OWNER_CHAT_ID:
        return jsonify({"ok": False}), 500

    try:
        response = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            json={"chat_id": OWNER_CHAT_ID, "text": message},
            timeout=15
        )
        if not response.ok or not response.json().get("ok"):
            return jsonify({"ok": False}), 500
    except requests.RequestException:
        return jsonify({"ok": False}), 500

    return jsonify({"ok": True})


@app.route("/telegram-webhook", methods=["POST"])
def telegram_webhook():
    if not WEBHOOK_SECRET:
        return "Not configured", 403

    if request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token"
    ) != WEBHOOK_SECRET:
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
