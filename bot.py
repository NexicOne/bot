import asyncio
import os

from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, Sticker
from aiogram import F
from aiogram.types import CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder


load_dotenv()
bot = Bot(token=os.getenv("BOT_TOKEN"))
my_sticker = os.getenv("MY_STICKER")
dp = Dispatcher()

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer("Привет")

@dp.message(Command("counter"))
async def counter(message: Message):
    return await message.answer(f"Счётчик", reply_markup=keyboard)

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
        return await message.reply('Дипсику фотки свои кидайте, а не мне')
    if message.location:
        return await message.reply('Не катит, куда карту мне пихаешь')
    if message.video:
        return await message.reply('Не, давай текст')
    if message.video_note:
        return await message.reply('Не катит, пиши руками')
    return await message.reply(message.text)


builder = InlineKeyboardBuilder()
builder.button(text="+1", callback_data="inc")
builder.button(text="=0", callback_data="zero")
builder.button(text="-1", callback_data="dec")
builder.adjust(3)
keyboard = builder.as_markup()


users = {}
@dp.callback_query(F.data == "inc")
async def on_inc(callback: CallbackQuery):
    user = callback.from_user.id
    if user in users:
        users[user] += 1
    else:
        users[user] = 1
    await callback.message.edit_text(f"Счётчик: {users[user]}", reply_markup=keyboard)
    await callback.answer()

@dp.callback_query(F.data == "dec")
async def on_dec(callback: CallbackQuery):
    user = callback.from_user.id
    if user in users:
        users[user] -= 1
    else:
        users[user] = -1
    await callback.message.edit_text(f"Счётчик: {users[user]}", reply_markup=keyboard)
    await callback.answer()

@dp.callback_query(F.data == "zero")
async def on_zero(callback: CallbackQuery):
    user = callback.from_user.id
    users[user] = 0
    await callback.message.edit_text("Счётчик: 0", reply_markup=keyboard)
    await callback.answer()



async def main():
    await dp.start_polling(bot)

asyncio.run(main())