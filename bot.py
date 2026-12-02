import asyncio
import os
from email import message

from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message, Sticker

load_dotenv()
bot = Bot(token=os.getenv("BOT_TOKEN"))
my_sticker = os.getenv("MY_STICKER")
dp = Dispatcher()

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer("Привет")

@dp.message()
async def echo(message: Message):
    print("Оно:", message.text)
    if message.voice:
        return await message.reply("А эм сорри, я не умею слушать голосовые")
    if message.document:
        return await message.reply("Я вам не нейросеть, документики рассматривать")
    if message.sticker:
        return await message.reply_sticker(sticker=my_sticker)
    if message.photo:
        return await message.reply("я вам не дипсик, ему кидайте свои фотки")
    return await message.reply(message.text)




async def main():
    await dp.start_polling(bot)

asyncio.run(main())