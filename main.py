import asyncio
import os
import sqlite3
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = 8719143676

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

conn = sqlite3.connect("mafia.db")
cursor = conn.cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    name TEXT,
    money INTEGER DEFAULT 500,
    diamonds INTEGER DEFAULT 5,
    wins INTEGER DEFAULT 0
)
""")
conn.commit()

def get_user(user_id, name="O'yinchi"):
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        cursor.execute("INSERT INTO users (user_id, name) VALUES (?, ?)", (user_id, name))
        conn.commit()
        return (user_id, name, 500, 5, 0)
    return user

@dp.message(Command("start"), F.chat.type == "private")
async def cmd_start(message: types.Message):
    user = get_user(message.from_user.id, message.from_user.full_name)
    me = await bot.get_me()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👤 Profilim", callback_data="profile"),
         InlineKeyboardButton(text="🛒 Do'kon", callback_data="shop")],
        [InlineKeyboardButton(text="➕ Guruhga qo'shish", url=f"https://t.me{me.username}?startgroup=true")]
    ])
    await message.answer(
        f"👋 Salom, <b>{message.from_user.full_name}</b>!\n"
        f"🎭 <b>Mafia Bot</b>ga xush kelibsiz.\n\n"
        f"💵 Pul: <b>{user[2]} $</b>\n"
        f"💎 Olmos: <b>{user[3]}</b>",
        parse_mode="HTML",
        reply_markup=kb
    )

@dp.callback_query(F.data == "profile")
async def cb_profile(call: types.CallbackQuery):
    user = get_user(call.from_user.id, call.from_user.full_name)
    await call.answer()
    await call.message.edit_text(
        f"👤 <b>Sizning profilingiz:</b>\n\n"
        f"🆔 ID: <code>{user[0]}</code>\n"
        f"💵 Pul: <b>{user[2]} $</b>\n"
        f"💎 Olmos: <b>{user[3]}</b>\n"
        f"🏆 G'alabalar: <b>{user[4]}</b>",
        parse_mode="HTML"
    )

@dp.message(Command("money"))
async def cmd_money(message: types.Message):
    user = get_user(message.from_user.id, message.from_user.full_name)
    await message.reply(f"💰 <b>{message.from_user.full_name}</b> hisobida:\n💵 <b>{user[2]} $</b> | 💎 <b>{user[3]} olmos</b>", parse_mode="HTML")

@dp.message(Command("give"))
async def cmd_give(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    if not message.reply_to_message:
        return await message.reply("❗ Pul berish uchun o'yinchining xabariga <b>Reply</b> qilib <code>/give 1000</code> deb yozing.", parse_mode="HTML")
    try:
        amount = int(message.text.split()[1])
        target = message.reply_to_message.from_user
        get_user(target.id, target.full_name)
        cursor.execute("UPDATE users SET money = money + ? WHERE user_id = ?", (amount, target.id))
        conn.commit()
        await message.reply(f"✅ <b>{target.full_name}</b> hisobiga <b>{amount} $</b> qo'shildi!", parse_mode="HTML")
    except Exception:
        await message.reply("❌ Xato! Misol: <code>/give 500</code>", parse_mode="HTML")

@dp.message(Command("giveaway"))
async def cmd_giveaway(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎁 Qatnashish (500 $)", callback_data="join_gw")]
    ])
    await message.answer("🎉 <b>GIVEAWAY BOSHLANDI!</b>\nSovrin: <b>500 $</b>\nPastdagi tugmani bosing!", parse_mode="HTML", reply_markup=kb)

@dp.callback_query(F.data == "join_gw")
async def cb_join_gw(call: types.CallbackQuery):
    get_user(call.from_user.id, call.from_user.full_name)
    cursor.execute("UPDATE users SET money = money + 500 WHERE user_id = ?", (call.from_user.id,))
    conn.commit()
    await call.answer("🎉 Tabriklaymiz! Sizga 500 $ berildi!", show_alert=True)

games = {}

@dp.message(Command("game"), F.chat.type.in_({"group", "supergroup"}))
async def cmd_game(message: types.Message):
    chat_id = message.chat.id
    games[chat_id] = []
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ O'yinga qo'shilish", callback_data="join_game")]
    ])
    await message.answer("🎭 <b>Mafia o'yini uchun ro'yxatdan o'tish boshlandi!</b>\nO'yinchilar soni: 0 / 30", parse_mode="HTML", reply_markup=kb)

@dp.callback_query(F.data == "join_game")
async def cb_join_game(call: types.CallbackQuery):
    chat_id = call.message.chat.id
    user = (call.from_user.id, call.from_user.full_name)
    if chat_id not in games:
        return await call.answer("O'yin faol emas!", show_alert=True)
    if user in games[chat_id]:
        return await call.answer("Siz allaqachon ro'yxatdasiz!")
    if len(games[chat_id]) >= 30:
        return await call.answer("Joy to'lgan (maksimum 30 kishi)!", show_alert=True)
    
    games[chat_id].append(user)
    names = "\n".join([f"{i+1}. {u[1]}" for i, u in enumerate(games[chat_id])])
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ O'yinga qo'shilish", callback_data="join_game")]
    ])
    await call.message.edit_text(
        f"🎭 <b>Mafia o'yini uchun ro'yxatdan o'tish boshlandi!</b>\n"
        f"O'yinchilar soni: <b>{len(games[chat_id])} / 30</b>\n\n{names}",
        parse_mode="HTML",
        reply_markup=kb
    )
    await call.answer("✅ O'yinga qo'shildingiz!")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

