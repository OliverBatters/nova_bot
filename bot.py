import asyncio
import json
import logging
import os
import re
from datetime import datetime

import gspread
from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import Message
from aiohttp import web
from google.oauth2.service_account import Credentials

# === НАСТРОЙКИ (переменные окружения) ===
BOT_TOKEN = os.environ["BOT_TOKEN"]
SPREADSHEET_ID = os.environ["SPREADSHEET_ID"]
SHEET_NAME = os.environ.get("SHEET_NAME", "Задача 2")
CREDS_JSON = os.environ["GOOGLE_CREDS_JSON"]  # содержимое credentials.json как строка

EMAIL_RE = re.compile(r"^[\w\.-]+@[\w\.-]+\.\w+$")

# === GOOGLE SHEETS ===
creds = Credentials.from_service_account_info(
    json.loads(CREDS_JSON),
    scopes=["https://www.googleapis.com/auth/spreadsheets"],
)
gc = gspread.authorize(creds)
sheet = gc.open_by_key(SPREADSHEET_ID).worksheet(SHEET_NAME)

# === BOT ===
logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет! Отправь мне любой email — я сохраню его в таблицу."
    )


@dp.message(F.text)
async def handle_email(message: Message):
    text = message.text.strip()

    # Мягкая проверка: есть ли @ и точка
    if "@" not in text or "." not in text:
        await message.answer("Похоже, это не email. Попробуй ещё раз, например: test@mail.com")
        return

    # Строгая проверка (можно закомментировать, если нужно принимать «любой» текст)
    # if not EMAIL_RE.match(text):
    #     await message.answer("Некорректный формат email. Пример: test@mail.com")
    #     return

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    user = message.from_user
    username = f"@{user.username}" if user.username else f"id:{user.id}"

    try:
        sheet.append_row([now, username, text])
        await message.answer(f"✅ Email сохранён: <code>{text}</code>")
    except Exception:
        logging.exception("Ошибка записи в таблицу")
        await message.answer("⚠️ Не удалось сохранить email. Попробуй позже.")


async def start_web_server():
    async def health(request):
        return web.Response(text="ok")

    app = web.Application()
    app.router.add_get("/", health)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", int(os.environ.get("PORT", 8080)))
    await site.start()


async def main():
    await start_web_server()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())