"""LOGIX Telegram boti: akkauntni bog‘laydi va bildirishnomalarni yuboradi.

Ishga tushirish (backend ishlab turganda): python telegram_bot.py
"""
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env", encoding="utf-8-sig")
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
SECRET = os.environ.get("TELEGRAM_BOT_SECRET")
API = os.environ.get("LOGIX_API", "http://127.0.0.1:8000/api/v1") + "/telegram/"


def telegram(method, **data):
    r = requests.post(f"https://api.telegram.org/bot{TOKEN}/{method}", json=data, timeout=40)
    r.raise_for_status()
    return r.json()["result"]


def backend(method, path, **data):
    r = requests.request(method, API + path, json=data or None, headers={"X-Bot-Secret": SECRET}, timeout=15)
    return r


def handle(message):
    chat = message["chat"]
    if chat["type"] != "private":
        return
    command, _, code = message.get("text", "").partition(" ")
    if command == "/start" and code:
        ok = backend("POST", "link/", telegram_id=chat["id"], code=code.strip()).ok
        text = "Akkaunt bog‘landi." if ok else "Kod yaroqsiz yoki muddati o‘tgan."
    else:
        text = "Bog‘lash uchun LOGIX panelidagi kodni yuboring: /start KOD"
    telegram("sendMessage", chat_id=chat["id"], text=text)


def send_outbox():
    r = backend("GET", "outbox/")
    r.raise_for_status()
    for row in r.json():
        try:
            telegram("sendMessage", chat_id=row["telegram_id"], text=row["message"])
        except requests.RequestException:
            continue  # keyingi aylanishda qayta urinadi
        backend("POST", "outbox/", telegram_id=row["telegram_id"], id=row["id"])


def main():
    if not TOKEN or not SECRET:
        raise SystemExit(".env da TELEGRAM_BOT_TOKEN va TELEGRAM_BOT_SECRET bo‘lishi kerak.")
    offset = 0
    print("Bot ishga tushdi.")
    while True:
        try:
            for update in telegram("getUpdates", offset=offset, timeout=5):
                offset = update["update_id"] + 1
                if "message" in update:
                    handle(update["message"])
            send_outbox()
        except requests.RequestException as error:
            # Xato matnida token bo‘lishi mumkin, faqat turi chiqariladi.
            print("Ulanish xatosi:", type(error).__name__)
            time.sleep(5)


if __name__ == "__main__":
    main()
