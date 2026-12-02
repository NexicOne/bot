import asyncio
import os
import db
import game

from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart, Command
from aiogram.types import Message
from aiogram import F
from aiogram.types import CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext


load_dotenv()
bot = Bot(token=os.getenv("BOT_TOKEN_TWO"))
dp = Dispatcher()
START_SUM = int(os.getenv("SUM"))

COLOR_RU = {"red": "красное", "black": "чёрное", "zero": "zero"}

WELCOME_TEXT = """Ну шо вы, головы? Опять пришли лудоманить?🎰\nДобро пожаловать в лучшее казино
Это мини-социальный эксперимент, развлечение для меня и просто прикольная штука
Правила просты:\n
    1. Тут 18 красных ячеек, 18 черных и одна zero (на zero нельзя ставить)
    2. Ставить можно только на один из цветов: красный или чёрный
    3. У всех игроков одна общая сумма. Ставить можно только 10% от текущей суммы
    4. За каждого (!) игрока каждые три часа общая сумма пополняется на 5к\n
Крутим рулетку, фармим деньги, В С Ё!
Начать: /casino
Топ игроков: /top
кто наберет больше очков, куплю чизбургер"""

builder = InlineKeyboardBuilder()
builder.button(text="Чёрное🖤", callback_data="black")
builder.button(text="Красное❤️", callback_data="red")
builder.adjust(2)
keyboard = builder.as_markup()


class Bet(StatesGroup):
    waiting_amount = State()


def casino_text():
    # собирается при каждом показе, поэтому сумма всегда актуальная
    return f"Казино🎰\nСумма: {db.get_bank()}💰\n\nНа что ставим?"


@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(WELCOME_TEXT)


@dp.message(Command("casino"))
async def casino(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(casino_text(), reply_markup=keyboard)


@dp.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Ставка отменена. Новая игра: /casino")

MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}


@dp.message(Command("top"))
async def top(message: Message):
    rows = db.get_top(10)
    if not rows:
        return await message.answer("Пока никто не играл. Начни первым: /casino")

    lines = ["Топ игроков по чистому результату:\n"]
    for place, (name, result) in enumerate(rows, start=1):
        label = MEDALS.get(place, f"{place}.")
        shown = (name or "Аноним")[:20]
        lines.append(f"{label} {shown}: {result:+d}")

    # если игрок не попал в топ, показываем его место отдельной строкой
    rank = db.get_rank(message.from_user.id)
    if rank is not None and rank[0] > len(rows):
        lines.append(f"\nТвоё место: {rank[0]} ({rank[1]:+d})")

    await message.answer("\n".join(lines))

@dp.message(Command("stats"))
async def stats(message: Message):
    s = db.get_stats()

    rounds = s["rounds"]

    if rounds > 0:
        winrate = s["player_wins"] / rounds * 100
    else:
        winrate = 0

    await message.answer(
        f"📊 Статистика казино\n\n"
        f"Всего раундов: {rounds}\n"
        f"Всего поставлено: {s['total_bets']}\n"
        f"Средняя ставка: {s['avg_bet']:.2f}\n\n"

        f"Заработано на проигрышах: +{s['casino_winnings']}\n"
        f"Выплачено игрокам: -{s['casino_payouts']}\n\n"

        f"💰 Чистая прибыль казино: "
        f"{s['casino_profit']:+d}\n\n"

        f"Побед игроков: {s['player_wins']}\n"
        f"Процент побед игроков: {winrate:.2f}%\n\n"

        f"Текущий баланс: {s['bank']}"
    )



@dp.callback_query(F.data.in_({"red", "black"}))
async def choose_color(callback: CallbackQuery, state: FSMContext):
    limit = game.max_bet(db.get_bank())
    if limit == 0:
        await state.clear()
        await callback.message.answer("Юра, мы всё проебали, ставить нечего")
        return await callback.answer()
    await state.update_data(color=callback.data)
    await state.set_state(Bet.waiting_amount)
    await callback.message.answer(
        f"Ставка на {COLOR_RU[callback.data]}. "
        f"Сколько ставим? Максимум: {limit}\n(отмена: /cancel)"
    )
    await callback.answer()


@dp.message(Bet.waiting_amount)
async def got_amount(message: Message, state: FSMContext):
    data = await state.get_data()          # все await до проверки ставки
    bet, err = game.parse_bet(message.text, db.get_bank())
    if err:
        return await message.answer(err)   # состояние остаётся, можно повторить

    color = data["color"]
    rolled, win = game.play(color, bet)
    db.record_round(
        message.from_user.id, message.from_user.full_name,
        color, bet, rolled, win,
    )
    await state.clear()

    rolled_color = COLOR_RU[game.color_of(rolled)]
    h, m, s = db.get_time()
    if win:
        verdict = f"Угадали! Поднялись на {bet}📈"
    else:
        verdict = f"Проебали {bet}📉"
    await message.answer(
        f"Выпало: {rolled} ({rolled_color})\n{verdict}\n"
        f"Сумма: {db.get_bank()}💰\n\nЕщё раз: /casino\nТоп: /top\nСлед. пополнение через {h}:{m}:{s}"
    )


TOPUP_PERIOD = int(os.getenv("TOPUP_PERIOD"))
TOPUP_PER_PLAYER = int(os.getenv("TOPUP_PER_PLAYER"))


async def topup_loop():
    while True:
        try:
            added = db.apply_topup(TOPUP_PERIOD, TOPUP_PER_PLAYER)
            if added:
                print(f"Пополнение банка: +{added}")
        except Exception as e:
            print("Ошибка пополнения:", e)
        await asyncio.sleep(60)




async def main():
    db.init_db(START_SUM)
    topup_task = asyncio.create_task(topup_loop())
    await dp.start_polling(bot)

@dp.message()
async def echo(message: Message):
    if message.text is not None:
        return await message.reply(message.text)
    return await message.reply("Такое я не понимать")


if __name__ == "__main__":
    asyncio.run(main())