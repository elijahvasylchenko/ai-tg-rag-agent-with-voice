import asyncio
import os
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, Voice
from aiogram.filters import CommandStart, StateFilter
from aiogram.fsm.state import default_state
from aiogram.enums import ParseMode
from dotenv import load_dotenv
from openai import OpenAI
from rag import answer_question
from admin import router as admin_router

load_dotenv()

bot = Bot(token=os.getenv("BOT_TOKEN"))
oai = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

dp = Dispatcher()
dp.include_router(admin_router)


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привіт! Я асистент клініки Віта Дент.\nПитайте про послуги або запис."
    )


@dp.message(F.voice)
async def handle_voice(message: Message):
    voice: Voice = message.voice
    file = await bot.get_file(voice.file_id)

    file_path = f"/tmp/{voice.file_id}.ogg"
    await bot.download_file(file.file_path, file_path)

    with open(file_path, "rb") as audio_file:
        transcript = oai.audio.transcriptions.create(
            model="whisper-1",
            file=audio_file,
            language="uk",
        )

    text = transcript.text
    await message.answer(f"🎤 Ви сказали: <i>{text}</i>", parse_mode=ParseMode.HTML)

    try:
        await bot.send_chat_action(message.chat.id, "typing")
        reply = await answer_question(text)
        await message.answer(reply, parse_mode=ParseMode.HTML)
    except Exception as e:
        await message.answer(f"Помилка: {str(e)}")


@dp.message(F.text & ~F.text.startswith("/"), StateFilter(default_state))
async def handle_text(message: Message):
    await bot.send_chat_action(message.chat.id, "typing")
    reply = await answer_question(message.text)
    await message.answer(reply)


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
