
import os
import requests
import logging
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.getenv("BOT_TOKEN")
OWNER_CHAT_ID = os.getenv("OWNER_CHAT_ID")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
RENDER_URL = os.getenv("RENDER_EXTERNAL_URL")


def setup_webhook():
    if not BOT_TOKEN:
        logging.error("ОШИБКА: BOT_TOKEN отсутствует")
        return

    if not WEBHOOK_SECRET:
        logging.error("ОШИБКА: WEBHOOK_SECRET отсутствует")
        return

    if not RENDER_URL:
        logging.error("ОШИБКА: RENDER_EXTERNAL_URL отсутствует")
        return

    url = RENDER_URL.rstrip("/") + "/telegram-webhook"

    try:
        response = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook",
            json={
                "url": url,
                "secret_token": WEBHOOK_SECRET
            },
            timeout=15
        )
        logging.info("TELEGRAM WEBHOOK: %s", response.text)
    except Exception:
        logging.exception("ОШИБКА ПОДКЛЮЧЕНИЯ TELEGRAM")


@app.route("/")
def home():
    setup_webhook()
    return render_template("index.html")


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

    if text == "/start" and chat.get("id") and BOT_TOKEN:
        try:
            requests.post(
                f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
                json={
                    "chat_id": chat["id"],
                    "text": f"Бот подключён! Твой Telegram ID: {chat['id']}"
                },
                timeout=15
            )
        except Exception:
            logging.exception("ОШИБКА ОТВЕТА БОТА")

    return "OK"


@app.route("/api/submit", methods=["POST"])
def submit():
    data = request.get_json(silent=True) or {}

    if not BOT_TOKEN or not OWNER_CHAT_ID:
        return jsonify({"ok": False}), 500

    message = (
        "💌 Новое сообщение от OurDate2027!\n\n"
        f"Ответ: {data.get('answer', '')}\n"
        f"Дата: {data.get('date', '')}\n"
        f"Место: {data.get('place', '')}\n"
        f"Еда: {data.get('food', '')}\n"
        f"Настроение: {data.get('mood', '')}\n"
        f"Пожелание: {data.get('note', '') or 'Не указано'}"
    )

    try:
        response = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            json={"chat_id": OWNER_CHAT_ID, "text": message},
            timeout=15
        )
        if not response.ok or not response.json().get("ok"):
            logging.error("ОШИБКА ОТПРАВКИ: %s", response.text)
            return jsonify({"ok": False}), 500
    except Exception:
        logging.exception("ОШИБКА ОТПРАВКИ СООБЩЕНИЯ")
        return jsonify({"ok": False}), 500

    return jsonify({"ok": True})
