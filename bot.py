#!/usr/bin/env python3
"""
IFORA MARKET - Telegram Bot
Premium kiyim-kechak do'koni boti
"""
import aiohttp.resolver
aiohttp.resolver.DefaultResolver = aiohttp.resolver.ThreadedResolver
import asyncio
import logging
import os
import json
import random
import string
from datetime import datetime
from typing import Optional

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton,
    ReplyKeyboardRemove, InputMediaPhoto
)
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from database import Database
from ai_service import AIService
from config import Config

from aiogram.client.session.aiohttp import AiohttpSession
from aiohttp import AsyncResolver

session = AiohttpSession()
bot = Bot(token=Config.BOT_TOKEN, session=session)
# Config
config = Config()
db = Database()
ai_service = AIService()

bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())


# ═══════════════════════════════════════════
#              FSM STATES
# ═══════════════════════════════════════════
class AddProduct(StatesGroup):
    photo = State()
    video = State()
    name = State()
    sizes = State()
    colors = State()
    price = State()
    discount = State()
    stock = State()
    category = State()
    confirm = State()

class EditProduct(StatesGroup):
    get_id = State()
    choose_field = State()
    new_value = State()
    new_photo = State()
    new_video = State()

class BroadcastState(StatesGroup):
    message = State()

class ChannelPostState(StatesGroup):
    product_id = State()
    caption = State()

class CustomMessageState(StatesGroup):
    message = State()

class GiveAdminState(StatesGroup):
    user_id = State()

class AddPromoState(StatesGroup):
    product_id = State()
    discount = State()

class UserState(StatesGroup):
    browsing = State()
    search = State()


# ═══════════════════════════════════════════
#              KEYBOARDS
# ═══════════════════════════════════════════
def main_menu_keyboard():
    kb = ReplyKeyboardBuilder()
    kb.row(
        KeyboardButton(text="🔥 Trend mahsulotlar"),
        KeyboardButton(text="🎁 Aksiyadagi mahsulotlar")
    )
    kb.row(
        KeyboardButton(text="🆕 Yangi kelgan mahsulotlar"),
        KeyboardButton(text="🔍 Qidirish")
    )
    kb.row(
        KeyboardButton(text="👔 Erkaklar kiyimi"),
        KeyboardButton(text="👗 Ayollar kiyimi")
    )
    kb.row(
        KeyboardButton(text="👟 Oyoq kiyimlar"),
        KeyboardButton(text="🧒 Bolalar kiyimi")
    )
    kb.row(
        KeyboardButton(text="❤️ Sevimlilar"),
        KeyboardButton(text="📦 Mening zakazlarim")
    )
    kb.row(
        KeyboardButton(text="📞 Murojat"),
        KeyboardButton(text="ℹ️ Haqimizda")
    )
    return kb.as_markup(resize_keyboard=True)


def product_keyboard(product_id: str, is_favorite: bool = False):
    builder = InlineKeyboardBuilder()
    fav_text = "💔 Sevimlilardan olib tashlash" if is_favorite else "❤️ Sevimlilarga qo'shish"
    builder.row(
        InlineKeyboardButton(text="🛒 Zakaz qilish", callback_data=f"order:{product_id}"),
        InlineKeyboardButton(text="➡️ Keyingi mahsulot", callback_data=f"next:{product_id}")
    )
    builder.row(
        InlineKeyboardButton(text=fav_text, callback_data=f"fav:{product_id}"),
    )
    builder.row(
        InlineKeyboardButton(text="📤 Do'stlarga ulashish", switch_inline_query=f"product_{product_id}"),
        InlineKeyboardButton(text="📍 Manzilni ochish", callback_data="location")
    )
    builder.row(
        InlineKeyboardButton(text="🔥 O'xshash mahsulotlar", callback_data=f"similar:{product_id}")
    )
    return builder.as_markup()


def admin_panel_keyboard():
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📦 Mahsulot qo'shish", callback_data="admin:add_product"),
        InlineKeyboardButton(text="✏️ Mahsulotni o'zgartirish", callback_data="admin:edit_product")
    )
    builder.row(
        InlineKeyboardButton(text="🗑 Mahsulotni o'chirish", callback_data="admin:delete_product"),
        InlineKeyboardButton(text="📢 Hammaga xabar", callback_data="admin:broadcast")
    )
    builder.row(
        InlineKeyboardButton(text="📡 Kanalga mahsulot yuborish", callback_data="admin:channel_product"),
        InlineKeyboardButton(text="📝 Maxsus xabar", callback_data="admin:custom_message")
    )
    builder.row(
        InlineKeyboardButton(text="👮 Admin berish", callback_data="admin:give_admin"),
        InlineKeyboardButton(text="📊 Statistika", callback_data="admin:stats")
    )
    builder.row(
        InlineKeyboardButton(text="🎁 Aksiya qo'shish", callback_data="admin:add_promo"),
        InlineKeyboardButton(text="🔥 Trendga chiqarish", callback_data="admin:set_trend")
    )
    return builder.as_markup()


def edit_product_fields_keyboard(product_id: str):
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🖼 Rasmni o'zgartirish", callback_data=f"edit_field:photo:{product_id}"),
        InlineKeyboardButton(text="🎬 Videoni o'zgartirish", callback_data=f"edit_field:video:{product_id}")
    )
    builder.row(
        InlineKeyboardButton(text="📝 Nomini o'zgartirish", callback_data=f"edit_field:name:{product_id}"),
        InlineKeyboardButton(text="📏 Razmerini o'zgartirish", callback_data=f"edit_field:sizes:{product_id}")
    )
    builder.row(
        InlineKeyboardButton(text="🎨 Rangini o'zgartirish", callback_data=f"edit_field:colors:{product_id}"),
        InlineKeyboardButton(text="💰 Narxini o'zgartirish", callback_data=f"edit_field:price:{product_id}")
    )
    builder.row(
        InlineKeyboardButton(text="🔥 Chegirmani o'zgartirish", callback_data=f"edit_field:discount:{product_id}"),
        InlineKeyboardButton(text="📡 Kanal postni edit", callback_data=f"edit_field:channel_post:{product_id}")
    )
    builder.row(
        InlineKeyboardButton(text="🔙 Admin panelga qaytish", callback_data="admin:back")
    )
    return builder.as_markup()


def category_keyboard():
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="👔 Erkaklar kiyimi", callback_data="cat:men"),
        InlineKeyboardButton(text="👗 Ayollar kiyimi", callback_data="cat:women")
    )
    builder.row(
        InlineKeyboardButton(text="👟 Oyoq kiyimlar", callback_data="cat:shoes"),
        InlineKeyboardButton(text="🧒 Bolalar kiyimi", callback_data="cat:kids")
    )
    builder.row(
        InlineKeyboardButton(text="🔥 Trend", callback_data="cat:trend"),
        InlineKeyboardButton(text="🎁 Aksiya", callback_data="cat:promo")
    )
    builder.row(
        InlineKeyboardButton(text="🆕 Yangi kelgan", callback_data="cat:new")
    )
    return builder.as_markup()


def confirm_keyboard():
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Tasdiqlash", callback_data="confirm:yes"),
        InlineKeyboardButton(text="❌ Bekor qilish", callback_data="confirm:no")
    )
    return builder.as_markup()


def skip_keyboard():
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="⏭ O'tkazib yuborish", callback_data="skip")
    )
    return builder.as_markup()


# ═══════════════════════════════════════════
#         PRODUCT CARD FORMATTER
# ═══════════════════════════════════════════
def format_product_card(product: dict) -> str:
    discount_line = f"\n🔥 Chegirma: {product.get('discount', 0)}%" if product.get('discount', 0) > 0 else ""
    
    original_price = product.get('price', 0)
    discount = product.get('discount', 0)
    if discount > 0:
        discounted_price = int(original_price * (100 - discount) / 100)
        price_line = f"💸 Kiyim narxi: ~~{original_price:,} so'm~~ → **{discounted_price:,} so'm**"
    else:
        price_line = f"💸 Kiyim narxi: {original_price:,} so'm"
    
    rating = product.get('rating', 5.0)
    stars = "⭐" * int(rating) + ("½" if rating % 1 >= 0.5 else "")
    
    text = f"""╔══════════════════════╗
║  🏬 IFORA MARKET ║
╚══════════════════════╝

🆔 Kiyim ID: `{product['id']}`

🖼 Kiyim Rasimi: ↑
👕 Kiyim nomi: **{product['name']}**
🎗 Kiyim Razmerlari: {product.get('sizes', 'S, M, L, XL')}
🎨 Kiyim ranglari: {product.get('colors', 'Ko\'p rangli')}{discount_line}
{price_line}
📦 Mahsulot soni: {product.get('stock', 0)} dona
⭐ Mahsulot reytingi: {stars} ({rating}/5)

🚀 Manzil: Urgut g'o's qishlog'i, Oqil bobo market 1-filiali yonida
📞 Murojat: @salokhiddindev"""
    return text


# ═══════════════════════════════════════════
#            MAIN HANDLERS
# ═══════════════════════════════════════════
@dp.message(CommandStart())
async def start_handler(message: types.Message):
    await db.add_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    
    welcome_text = f"""🏬 IFORA MARKET

Assalomu alaykum, **{message.from_user.first_name}**! 👋

🎉 IFORA MARKET botiga xush kelibsiz!

Bu yerda siz eng sifatli va trenddagi kiyimlarni topasiz.

✨ **Nima qila olasiz:**
• 🔥 Trend mahsulotlarni ko'rish
• 🎁 Aksiyalardagi kiyimlar
• 🆕 Yangi kelgan mahsulotlar
• ❤️ Sevimlilar ro'yxati
• 🛒 Osonlik bilan zakaz berish

Pastdagi menyudan tanlang 👇"""

    await message.answer(welcome_text, reply_markup=main_menu_keyboard(), parse_mode="Markdown")


@dp.message(Command("admin"))
async def admin_command(message: types.Message):
    if not await db.is_admin(message.from_user.id):
        await message.answer("⛔ Sizda admin huquqlari yo'q.")
        return
    
    stats = await db.get_stats()
    text = f"""👑 ADMIN PANEL


📊 **Tezkor statistika:**
👥 Foydalanuvchilar: {stats['users']}
📦 Mahsulotlar: {stats['products']}
🛒 Zakazlar: {stats['orders']}
❤️ Sevimlilar: {stats['favorites']}

Quyidagi bo'limlardan birini tanlang 👇"""
    
    await message.answer(text, reply_markup=admin_panel_keyboard(), parse_mode="Markdown")


# ═══════════════════════════════════════════
#           MENU HANDLERS
# ═══════════════════════════════════════════
@dp.message(F.text == "🔥 Trend mahsulotlar")
async def trend_products(message: types.Message):
    products = await db.get_products(filter_type="trend", limit=1)
    if not products:
        await message.answer("😔 Hozircha trend mahsulotlar yo'q.")
        return
    await send_product(message, products[0])


@dp.message(F.text == "🎁 Aksiyadagi mahsulotlar")
async def promo_products(message: types.Message):
    products = await db.get_products(filter_type="promo", limit=1)
    if not products:
        await message.answer("😔 Hozircha aksiyali mahsulotlar yo'q.")
        return
    await send_product(message, products[0])


@dp.message(F.text == "🆕 Yangi kelgan mahsulotlar")
async def new_products(message: types.Message):
    products = await db.get_products(filter_type="new", limit=1)
    if not products:
        await message.answer("😔 Hozircha yangi mahsulotlar yo'q.")
        return
    await send_product(message, products[0])


@dp.message(F.text == "👔 Erkaklar kiyimi")
async def men_products(message: types.Message):
    products = await db.get_products(category="men", limit=1)
    if not products:
        await message.answer("😔 Hozircha erkaklar kiyimlari yo'q.")
        return
    await send_product(message, products[0])


@dp.message(F.text == "👗 Ayollar kiyimi")
async def women_products(message: types.Message):
    products = await db.get_products(category="women", limit=1)
    if not products:
        await message.answer("😔 Hozircha ayollar kiyimlari yo'q.")
        return
    await send_product(message, products[0])


@dp.message(F.text == "👟 Oyoq kiyimlar")
async def shoes_products(message: types.Message):
    products = await db.get_products(category="shoes", limit=1)
    if not products:
        await message.answer("😔 Hozircha oyoq kiyimlar yo'q.")
        return
    await send_product(message, products[0])


@dp.message(F.text == "🧒 Bolalar kiyimi")
async def kids_products(message: types.Message):
    products = await db.get_products(category="kids", limit=1)
    if not products:
        await message.answer("😔 Hozircha bolalar kiyimlari yo'q.")
        return
    await send_product(message, products[0])


@dp.message(F.text == "🔍 Qidirish")
async def search_handler(message: types.Message, state: FSMContext):
    await state.set_state(UserState.search)
    await message.answer("🔍 Qidirmoqchi bo'lgan kiyim nomini yozing:", 
                         reply_markup=ReplyKeyboardMarkup(
                             keyboard=[[KeyboardButton(text="🔙 Ortga")]],
                             resize_keyboard=True
                         ))


@dp.message(UserState.search)
async def process_search(message: types.Message, state: FSMContext):
    if message.text == "🔙 Ortga":
        await state.clear()
        await message.answer("Asosiy menyu:", reply_markup=main_menu_keyboard())
        return
    
    query = message.text.strip()
    
    # AI orqali qidirish
    ai_result = await ai_service.search_products(query)
    products = await db.search_products(query)
    
    if not products:
        await message.answer(
            f"😔 '{query}' bo'yicha mahsulot topilmadi.\n\n"
            "💡 Boshqa so'z bilan urinib ko'ring.",
            reply_markup=main_menu_keyboard()
        )
        await state.clear()
        return
    
    await state.clear()
    await send_product(message, products[0])


@dp.message(F.text == "❤️ Sevimlilar")
async def favorites_handler(message: types.Message):
    favorites = await db.get_favorites(message.from_user.id)
    if not favorites:
        await message.answer("😔 Sizning sevimlilar ro'yxatingiz bo'sh.\n\n"
                             "❤️ Mahsulotlarga sevimli qo'shish uchun mahsulot kartasidagi tugmani bosing.")
        return
    await send_product(message, favorites[0])


@dp.message(F.text == "📦 Mening zakazlarim")
async def my_orders(message: types.Message):
    orders = await db.get_user_orders(message.from_user.id)
    if not orders:
        await message.answer("📦 Sizda hali zakazlar yo'q.\n\n🛒 Kiyim tanlang va zakaz bering!")
        return
    
    text = "📦 **Sizning zakazlaringiz:**\n\n"
    for order in orders[:10]:
        text += f"• `{order['product_id']}` — {order['product_name']} | {order['created_at'][:10]}\n"
    
    await message.answer(text, parse_mode="Markdown")


@dp.message(F.text == "📞 Murojat")
async def contact_handler(message: types.Message):
    text = """📞 BOG'LANISH   


📞 **Murojat uchun:**

1️⃣ **Tel:** +998 87 848-98-68
2️⃣ **Telegram:** @salokhiddindev

🕐 **Ish vaqti:** 9:00 - 21:00
📍 **Manzil:** Urgut g'o's qishlog'i, Oqil bobo market 1-filiali yonida

Sizning savollaringizga javob berishdan mamnunmiz! 🤝"""
    
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="💬 Telegram orqali yozish", url="https://t.me/salokhiddindev")
    )
    builder.row(
        InlineKeyboardButton(text="📍 Manzilni ko'rish", callback_data="location")
    )
    
    await message.answer(text, reply_markup=builder.as_markup(), parse_mode="Markdown")


@dp.message(F.text == "ℹ️ Haqimizda")
async def about_handler(message: types.Message):
    text = """╔══════════════════════════════╗
║   🏬 IFORA MARKET   ║
╚══════════════════════════════╝

🌟 **IFORA MARKET** — bu sifatli va zamonaviy kiyimlar do'koni!

👔 Biz taklif qilamiz:
• Erkaklar, ayollar va bolalar kiyimlari
• Oyoq kiyimlar va aksessuarlar
• Eng yangi trend mahsulotlar
• Katta chegirmalar va aksiyalar

✨ **Nima uchun biz?**
✅ Yuqori sifat kafolati
✅ Qulay narxlar
✅ Tez yetkazib berish
✅ 24/7 mijozlarga xizmat

📍 **Manzil:** Urgut g'o's qishlog'i, Oqil bobo market 1-filiali yonida
📞 **Tel:** +998 87 848-98-68
💬 **Tg:** @salokhiddindev"""
    
    await message.answer(text, parse_mode="Markdown")


# ═══════════════════════════════════════════
#          PRODUCT CALLBACK HANDLERS
# ═══════════════════════════════════════════
@dp.callback_query(F.data.startswith("order:"))
async def order_product(callback: types.CallbackQuery):
    product_id = callback.data.split(":")[1]
    product = await db.get_product(product_id)
    
    if not product:
        await callback.answer("❌ Mahsulot topilmadi!", show_alert=True)
        return
    
    # Zakazni DBga saqlash
    await db.add_order(callback.from_user.id, product_id, product['name'])
    
    # Adminlarga xabar yuborish
    admins = await db.get_all_admins()
    order_text = f"""🛒 **YANGI ZAKAZ!**

👤 Mijoz: [{callback.from_user.full_name}](tg://user?id={callback.from_user.id})
🆔 User ID: `{callback.from_user.id}`
📦 Mahsulot: {product['name']}
🏷 ID: `{product_id}`
💸 Narx: {product.get('price', 0):,} so'm
📅 Vaqt: {datetime.now().strftime('%d.%m.%Y %H:%M')}"""
    
    for admin_id in admins:
        try:
            await bot.send_message(admin_id, order_text, parse_mode="Markdown")
        except:
            pass
    
    await callback.answer("✅ Zakazingiz qabul qilindi!", show_alert=True)
    
    # Salokhiddindev chatiga o'tish
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="💬 @salokhiddindev bilan bog'lanish", url="https://t.me/salokhiddindev")
    )
    
    await callback.message.answer(
        f"✅ **Zakazingiz qabul qilindi!**\n\n"
        f"📦 Mahsulot: **{product['name']}**\n"
        f"🆔 ID: `{product_id}`\n\n"
        f"📞 Tez orada @salokhiddindev siz bilan bog'lanadi!\n"
        f"Yoki o'zingiz bog'laning 👇",
        reply_markup=builder.as_markup(),
        parse_mode="Markdown"
    )


@dp.callback_query(F.data.startswith("next:"))
async def next_product(callback: types.CallbackQuery):
    current_id = callback.data.split(":")[1]
    
    # Keyingi mahsulotni olish
    product = await db.get_next_product(current_id)
    if not product:
        product = await db.get_random_product()
    
    if not product:
        await callback.answer("😔 Boshqa mahsulot yo'q!", show_alert=True)
        return
    
    await callback.answer()
    
    # AI tavsiya - user ko'rgan mahsulotni saqlash
    await db.add_view_history(callback.from_user.id, current_id)
    
    is_fav = await db.is_favorite(callback.from_user.id, product['id'])
    caption = format_product_card(product)
    
    try:
        if product.get('photo'):
            await callback.message.edit_media(
                InputMediaPhoto(media=product['photo'], caption=caption, parse_mode="Markdown"),
                reply_markup=product_keyboard(product['id'], is_fav)
            )
        else:
            await callback.message.edit_text(caption, reply_markup=product_keyboard(product['id'], is_fav), parse_mode="Markdown")
    except:
        await send_product_to_chat(callback.message.chat.id, product, is_fav)


@dp.callback_query(F.data.startswith("fav:"))
async def toggle_favorite(callback: types.CallbackQuery):
    product_id = callback.data.split(":")[1]
    
    is_fav = await db.is_favorite(callback.from_user.id, product_id)
    
    if is_fav:
        await db.remove_favorite(callback.from_user.id, product_id)
        await callback.answer("💔 Sevimlilardan olib tashlandi!", show_alert=True)
    else:
        await db.add_favorite(callback.from_user.id, product_id)
        await callback.answer("❤️ Sevimlilarga qo'shildi!", show_alert=True)
    
    # Tugmani yangilash
    product = await db.get_product(product_id)
    if product:
        new_markup = product_keyboard(product_id, not is_fav)
        try:
            await callback.message.edit_reply_markup(reply_markup=new_markup)
        except:
            pass


@dp.callback_query(F.data == "location")
async def send_location(callback: types.CallbackQuery):
    await callback.answer()
    # Urgut, Samarqand viloyati koordinatalari
    await bot.send_location(
        callback.message.chat.id,
        latitude=39.4051,
        longitude=66.8274
    )
    await bot.send_message(
        callback.message.chat.id,
        "📍 **Manzil:**\nUrgut g'o's qishlog'i, Oqil bobo market 1-filiali yonida\n\n"
        "🕐 **Ish vaqti:** 8:00 - 22:00",
        parse_mode="Markdown"
    )


@dp.callback_query(F.data.startswith("similar:"))
async def similar_products(callback: types.CallbackQuery):
    product_id = callback.data.split(":")[1]
    product = await db.get_product(product_id)
    
    if not product:
        await callback.answer("❌ Mahsulot topilmadi!", show_alert=True)
        return
    
    await callback.answer()
    
    # AI orqali o'xshash mahsulotlarni topish
    similar = await db.get_similar_products(product_id, product.get('category', ''), limit=3)
    
    if not similar:
        await callback.message.answer("😔 O'xshash mahsulotlar topilmadi.")
        return
    
    await callback.message.answer("🔥 **O'xshash mahsulotlar:**", parse_mode="Markdown")
    for prod in similar:
        await send_product_to_chat(callback.message.chat.id, prod)


# ═══════════════════════════════════════════
#            INLINE MODE
# ═══════════════════════════════════════════
@dp.inline_query()
async def inline_handler(inline_query: types.InlineQuery):
    query = inline_query.query
    
    if query.startswith("product_"):
        product_id = query.replace("product_", "")
        product = await db.get_product(product_id)
        
        if product:
            result = types.InlineQueryResultArticle(
                id=product_id,
                title=f"🏷 {product['name']}",
                description=f"💸 {product.get('price', 0):,} so'm | 📏 {product.get('sizes', '')}",
                input_message_content=types.InputTextMessageContent(
                    message_text=f"🏬 **IFORA MARKET**\n\n"
                                 f"👕 {product['name']}\n"
                                 f"💸 {product.get('price', 0):,} so'm\n"
                                 f"🎗 Razmerlar: {product.get('sizes', '')}\n\n"
                                 f"🤖 Ko'rish uchun: @iforamarket_bot",
                    parse_mode="Markdown"
                )
            )
            await inline_query.answer([result], cache_time=60)
    else:
        products = await db.search_products(query, limit=5)
        results = []
        for prod in products:
            result = types.InlineQueryResultArticle(
                id=prod['id'],
                title=f"👕 {prod['name']}",
                description=f"💸 {prod.get('price', 0):,} so'm",
                input_message_content=types.InputTextMessageContent(
                    message_text=f"🏬 **IFORA MARKET** dan: {prod['name']}\n💸 {prod.get('price', 0):,} so'm",
                    parse_mode="Markdown"
                )
            )
            results.append(result)
        await inline_query.answer(results, cache_time=30)


# ═══════════════════════════════════════════
#            ADMIN PANEL HANDLERS
# ═══════════════════════════════════════════
@dp.callback_query(F.data == "admin:back")
async def admin_back(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    if not await db.is_admin(callback.from_user.id):
        await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)
        return
    await callback.message.edit_text(
        "👑 **Admin Panel**\n\nBo'limni tanlang:",
        reply_markup=admin_panel_keyboard(),
        parse_mode="Markdown"
    )


# --- ADD PRODUCT ---
@dp.callback_query(F.data == "admin:add_product")
async def admin_add_product(callback: types.CallbackQuery, state: FSMContext):
    if not await db.is_admin(callback.from_user.id):
        await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)
        return
    await state.set_state(AddProduct.photo)
    await callback.message.answer(
        "📸 **Yangi mahsulot qo'shish**\n\n"
        "1/8 - Kiyim rasmini yuboring:",
        parse_mode="Markdown"
    )
    await callback.answer()


@dp.message(AddProduct.photo, F.photo)
async def add_product_photo(message: types.Message, state: FSMContext):
    photo_id = message.photo[-1].file_id
    await state.update_data(photo=photo_id)
    await state.set_state(AddProduct.video)
    await message.answer(
        "2/8 - Video yuborish (ixtiyoriy):",
        reply_markup=skip_keyboard()
    )


@dp.callback_query(F.data == "skip", AddProduct.video)
async def skip_video(callback: types.CallbackQuery, state: FSMContext):
    await state.update_data(video=None)
    await state.set_state(AddProduct.name)
    await callback.message.answer("3/8 - Kiyim nomini kiriting:")
    await callback.answer()


@dp.message(AddProduct.video, F.video)
async def add_product_video(message: types.Message, state: FSMContext):
    await state.update_data(video=message.video.file_id)
    await state.set_state(AddProduct.name)
    await message.answer("3/8 - Kiyim nomini kiriting:")


@dp.message(AddProduct.name)
async def add_product_name(message: types.Message, state: FSMContext):
    name = message.text.strip()
    
    # AI orqali kiyim nomini tekshirish
    is_clothing = await ai_service.verify_clothing_name(name)
    if not is_clothing:
        await message.answer(
            "⚠️ Bu kiyim nomi emas yoki noto'g'ri kiritilgan.\n"
            "Iltimos, to'g'ri kiyim nomini kiriting:"
        )
        return
    
    await state.update_data(name=name)
    await state.set_state(AddProduct.sizes)
    await message.answer("4/8 - Razmerlarni kiriting (masalan: XS, S, M, L, XL, XXL):")


@dp.message(AddProduct.sizes)
async def add_product_sizes(message: types.Message, state: FSMContext):
    await state.update_data(sizes=message.text.strip())
    await state.set_state(AddProduct.colors)
    await message.answer("5/8 - Ranglarni kiriting (masalan: Qizil, Ko'k, Yashil):")


@dp.message(AddProduct.colors)
async def add_product_colors(message: types.Message, state: FSMContext):
    await state.update_data(colors=message.text.strip())
    await state.set_state(AddProduct.price)
    await message.answer("6/8 - Narxini kiriting (so'mda, faqat raqam):")


@dp.message(AddProduct.price)
async def add_product_price(message: types.Message, state: FSMContext):
    try:
        price = int(message.text.strip().replace(" ", "").replace(",", ""))
        await state.update_data(price=price)
        await state.set_state(AddProduct.discount)
        await message.answer("7/8 - Chegirma foizini kiriting (0 dan 100 gacha, chegirma yo'q bo'lsa 0):")
    except:
        await message.answer("❌ Noto'g'ri format! Faqat raqam kiriting:")


@dp.message(AddProduct.discount)
async def add_product_discount(message: types.Message, state: FSMContext):
    try:
        discount = int(message.text.strip())
        if not 0 <= discount <= 100:
            raise ValueError
        await state.update_data(discount=discount)
        await state.set_state(AddProduct.stock)
        await message.answer("8/8 - Mahsulot sonini kiriting:")
    except:
        await message.answer("❌ Noto'g'ri! 0 dan 100 gacha raqam kiriting:")


@dp.message(AddProduct.stock)
async def add_product_stock(message: types.Message, state: FSMContext):
    try:
        stock = int(message.text.strip())
        await state.update_data(stock=stock)
        await state.set_state(AddProduct.category)
        await message.answer(
            "Kategoriyani tanlang:",
            reply_markup=category_keyboard()
        )
    except:
        await message.answer("❌ Noto'g'ri! Faqat raqam kiriting:")


@dp.callback_query(F.data.startswith("cat:"), AddProduct.category)
async def add_product_category(callback: types.CallbackQuery, state: FSMContext):
    category = callback.data.split(":")[1]
    await state.update_data(category=category)
    await state.set_state(AddProduct.confirm)
    
    data = await state.get_data()
    
    preview = f"""✅ **Mahsulot ma'lumotlari:**

👕 Nom: {data['name']}
🎗 Razmerlar: {data['sizes']}
🎨 Ranglar: {data['colors']}
💸 Narx: {data['price']:,} so'm
🔥 Chegirma: {data['discount']}%
📦 Soni: {data['stock']} dona
📂 Kategoriya: {category}

Tasdiqlaysizmi?"""
    
    await callback.message.answer(preview, reply_markup=confirm_keyboard(), parse_mode="Markdown")
    await callback.answer()


@dp.callback_query(F.data == "confirm:yes", AddProduct.confirm)
async def confirm_add_product(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    await state.clear()
    
    # Generate unique ID
    product_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
    
    product = {
        'id': product_id,
        'name': data['name'],
        'photo': data.get('photo'),
        'video': data.get('video'),
        'sizes': data['sizes'],
        'colors': data['colors'],
        'price': data['price'],
        'discount': data['discount'],
        'stock': data['stock'],
        'category': data['category'],
        'rating': 5.0,
        'is_trend': False,
        'is_new': True,
        'created_at': datetime.now().isoformat()
    }
    
    await db.add_product(product)
    
    # AI orqali mahsulot ma'lumotlarini to'ldirish
    ai_info = await ai_service.get_product_info(data['name'])
    
    await callback.message.answer(
        f"✅ **Mahsulot muvaffaqiyatli qo'shildi!**\n\n"
        f"🆔 ID: `{product_id}`\n"
        f"👕 Nom: {data['name']}\n\n"
        f"🤖 AI ma'lumot: {ai_info[:200] if ai_info else 'Mavjud emas'}",
        parse_mode="Markdown",
        reply_markup=admin_panel_keyboard()
    )
    await callback.answer()


@dp.callback_query(F.data == "confirm:no")
async def cancel_add_product(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.answer("❌ Bekor qilindi.", reply_markup=admin_panel_keyboard())
    await callback.answer()


# --- EDIT PRODUCT ---
@dp.callback_query(F.data == "admin:edit_product")
async def admin_edit_product(callback: types.CallbackQuery, state: FSMContext):
    if not await db.is_admin(callback.from_user.id):
        await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)
        return
    await state.set_state(EditProduct.get_id)
    await callback.message.answer("✏️ Tahrirlash uchun mahsulot IDsini kiriting:")
    await callback.answer()


@dp.message(EditProduct.get_id)
async def process_edit_id(message: types.Message, state: FSMContext):
    product_id = message.text.strip()
    product = await db.get_product(product_id)
    
    if not product:
        await message.answer("❌ Bunday ID li mahsulot topilmadi. Qaytadan kiriting:")
        return
    
    await state.update_data(product_id=product_id)
    await state.set_state(EditProduct.choose_field)
    await message.answer(
        f"✅ Mahsulot topildi: **{product['name']}**\n\nNimani o'zgartirmoqchisiz?",
        reply_markup=edit_product_fields_keyboard(product_id),
        parse_mode="Markdown"
    )


@dp.callback_query(F.data.startswith("edit_field:"))
async def edit_field_handler(callback: types.CallbackQuery, state: FSMContext):
    parts = callback.data.split(":")
    field = parts[1]
    product_id = parts[2]
    
    await state.update_data(edit_field=field, product_id=product_id)
    
    field_names = {
        "photo": "yangi rasmni",
        "video": "yangi videoni",
        "name": "yangi nomni",
        "sizes": "yangi razmerlarni",
        "colors": "yangi ranglarni",
        "price": "yangi narxni (faqat raqam)",
        "discount": "yangi chegirma foizini (0-100)",
        "channel_post": "yangi kanal post matnini"
    }
    
    prompt = f"📝 {field_names.get(field, 'yangi qiymat')} kiriting:"
    
    if field == "photo":
        await state.set_state(EditProduct.new_photo)
    elif field == "video":
        await state.set_state(EditProduct.new_video)
    else:
        await state.set_state(EditProduct.new_value)
    
    await callback.message.answer(prompt)
    await callback.answer()


@dp.message(EditProduct.new_photo, F.photo)
async def process_new_photo(message: types.Message, state: FSMContext):
    data = await state.get_data()
    photo_id = message.photo[-1].file_id
    
    await db.update_product(data['product_id'], 'photo', photo_id)
    await state.clear()
    await message.answer("✅ Rasm muvaffaqiyatli yangilandi!", reply_markup=admin_panel_keyboard())


@dp.message(EditProduct.new_video, F.video)
async def process_new_video(message: types.Message, state: FSMContext):
    data = await state.get_data()
    video_id = message.video.file_id
    
    await db.update_product(data['product_id'], 'video', video_id)
    await state.clear()
    await message.answer("✅ Video muvaffaqiyatli yangilandi!", reply_markup=admin_panel_keyboard())


@dp.message(EditProduct.new_value)
async def process_new_value(message: types.Message, state: FSMContext):
    data = await state.get_data()
    field = data['edit_field']
    value = message.text.strip()
    
    # Validate
    if field == 'price':
        try:
            value = int(value.replace(",", "").replace(" ", ""))
        except:
            await message.answer("❌ Noto'g'ri! Faqat raqam kiriting:")
            return
    elif field == 'discount':
        try:
            value = int(value)
            if not 0 <= value <= 100:
                raise ValueError
        except:
            await message.answer("❌ Noto'g'ri! 0-100 oralig'ida raqam kiriting:")
            return
    
    await db.update_product(data['product_id'], field, value)
    
    # Kanal postini ham yangilash
    if field == 'channel_post':
        try:
            product = await db.get_product(data['product_id'])
            if product and product.get('channel_message_id'):
                await bot.edit_message_caption(
                    chat_id=f"@iforaoptim",
                    message_id=product['channel_message_id'],
                    caption=value,
                    parse_mode="Markdown"
                )
        except Exception as e:
            logger.error(f"Channel edit error: {e}")
    
    await state.clear()
    await message.answer(f"✅ **{field}** muvaffaqiyatli yangilandi!", 
                         reply_markup=admin_panel_keyboard(),
                         parse_mode="Markdown")


# --- DELETE PRODUCT ---
@dp.callback_query(F.data == "admin:delete_product")
async def admin_delete_product(callback: types.CallbackQuery, state: FSMContext):
    if not await db.is_admin(callback.from_user.id):
        await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)
        return
    
    await callback.message.answer("🗑 O'chirish uchun mahsulot IDsini kiriting:")
    await state.set_state(EditProduct.get_id)
    await state.update_data(action="delete")
    await callback.answer()


# --- BROADCAST ---
@dp.callback_query(F.data == "admin:broadcast")
async def admin_broadcast(callback: types.CallbackQuery, state: FSMContext):
    if not await db.is_admin(callback.from_user.id):
        await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)
        return
    await state.set_state(BroadcastState.message)
    await callback.message.answer(
        "📢 **Hammaga xabar yuborish**\n\n"
        "Xabar matnini kiriting (rasm ham yubora olasiz):",
        parse_mode="Markdown"
    )
    await callback.answer()


@dp.message(BroadcastState.message)
async def process_broadcast(message: types.Message, state: FSMContext):
    await state.clear()
    users = await db.get_all_users()
    
    sent = 0
    failed = 0
    
    status_msg = await message.answer(f"📤 Yuborilmoqda... 0/{len(users)}")
    
    for user_id in users:
        try:
            if message.photo:
                await bot.send_photo(user_id, message.photo[-1].file_id, caption=message.caption or "")
            elif message.video:
                await bot.send_video(user_id, message.video.file_id, caption=message.caption or "")
            else:
                await bot.send_message(user_id, message.text)
            sent += 1
        except:
            failed += 1
        
        if sent % 10 == 0:
            try:
                await status_msg.edit_text(f"📤 Yuborilmoqda... {sent}/{len(users)}")
            except:
                pass
        
        await asyncio.sleep(0.05)
    
    await status_msg.edit_text(
        f"✅ **Xabar yuborildi!**\n\n"
        f"✓ Muvaffaqiyatli: {sent}\n"
        f"✗ Xatolik: {failed}",
        parse_mode="Markdown"
    )


# --- CHANNEL PRODUCT ---
@dp.callback_query(F.data == "admin:channel_product")
async def admin_channel_product(callback: types.CallbackQuery, state: FSMContext):
    if not await db.is_admin(callback.from_user.id):
        await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)
        return
    await state.set_state(ChannelPostState.product_id)
    await callback.message.answer("📡 Kanalga yuborish uchun mahsulot IDsini kiriting:")
    await callback.answer()


@dp.message(ChannelPostState.product_id)
async def process_channel_product_id(message: types.Message, state: FSMContext):
    product_id = message.text.strip()
    product = await db.get_product(product_id)
    
    if not product:
        await message.answer("❌ Mahsulot topilmadi! Qaytadan kiriting:")
        return
    
    await state.update_data(product_id=product_id)
    await state.set_state(ChannelPostState.caption)
    
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Standart caption", callback_data="channel:default"),
        InlineKeyboardButton(text="✏️ O'zim yozaman", callback_data="channel:custom")
    )
    
    await message.answer(
        f"📡 **{product['name']}** kanalga yuboriladi.\n\nCaption turini tanlang:",
        reply_markup=builder.as_markup(),
        parse_mode="Markdown"
    )


@dp.callback_query(F.data == "channel:default", ChannelPostState.caption)
async def channel_default_caption(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    await state.clear()
    
    product = await db.get_product(data['product_id'])
    caption = format_product_card(product)
    
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🛒 Zakaz qilish", url=f"https://t.me/salokhiddindev")
    )
    
    try:
        if product.get('photo'):
            msg = await bot.send_photo(
                "@iforaoptim",
                product['photo'],
                caption=caption,
                reply_markup=builder.as_markup(),
                parse_mode="Markdown"
            )
        else:
            msg = await bot.send_message(
                "@iforaoptim",
                caption,
                reply_markup=builder.as_markup(),
                parse_mode="Markdown"
            )
        
        # Save channel message ID for editing later
        await db.update_product(data['product_id'], 'channel_message_id', msg.message_id)
        await callback.message.answer("✅ Kanalga muvaffaqiyatli yuborildi!")
    except Exception as e:
        await callback.message.answer(f"❌ Xatolik: {e}")
    
    await callback.answer()


# --- CUSTOM MESSAGE to channel ---
@dp.callback_query(F.data == "admin:custom_message")
async def admin_custom_message(callback: types.CallbackQuery, state: FSMContext):
    if not await db.is_admin(callback.from_user.id):
        await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)
        return
    await state.set_state(CustomMessageState.message)
    await callback.message.answer(
        "📝 **Maxsus xabar**\n\nKanalga yuboriladigan xabarni kiriting:",
        parse_mode="Markdown"
    )
    await callback.answer()


@dp.message(CustomMessageState.message)
async def process_custom_message(message: types.Message, state: FSMContext):
    await state.clear()
    
    try:
        if message.photo:
            await bot.send_photo("@iforaoptim", message.photo[-1].file_id, 
                                  caption=message.caption or "", parse_mode="Markdown")
        elif message.video:
            await bot.send_video("@iforaoptim", message.video.file_id,
                                  caption=message.caption or "", parse_mode="Markdown")
        else:
            await bot.send_message("@iforaoptim", message.text, parse_mode="Markdown")
        
        await message.answer("✅ Xabar kanalga yuborildi!")
    except Exception as e:
        await message.answer(f"❌ Xatolik: {e}")


# --- GIVE ADMIN ---
@dp.callback_query(F.data == "admin:give_admin")
async def admin_give_admin(callback: types.CallbackQuery, state: FSMContext):
    if not await db.is_admin(callback.from_user.id):
        await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)
        return
    await state.set_state(GiveAdminState.user_id)
    await callback.message.answer(
        "👮 Admin berish uchun Telegram user ID kiriting:"
    )
    await callback.answer()


@dp.message(GiveAdminState.user_id)
async def process_give_admin(message: types.Message, state: FSMContext):
    try:
        user_id = int(message.text.strip())
        await state.clear()
        
        await db.add_admin(user_id)
        
        try:
            await bot.send_message(
                user_id,
                "🎉 Sizga **IFORA MARKET** botida admin huquqlari berildi!\n\n"
                "/admin buyrug'ini ishlating.",
                parse_mode="Markdown"
            )
        except:
            pass
        
        await message.answer(
            f"✅ **{user_id}** IDli foydalanuvchiga admin huquqlari berildi!",
            reply_markup=admin_panel_keyboard(),
            parse_mode="Markdown"
        )
    except:
        await message.answer("❌ Noto'g'ri ID! Faqat raqam kiriting:")


# --- STATISTICS ---
@dp.callback_query(F.data == "admin:stats")
async def admin_stats(callback: types.CallbackQuery):
    if not await db.is_admin(callback.from_user.id):
        await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)
        return
    
    stats = await db.get_detailed_stats()
    
    text = f"""📊 **IFORA MARKET Statistika**

👥 **Foydalanuvchilar:**
• Jami: {stats['total_users']}
• Bugun: {stats['today_users']}
• Bu hafta: {stats['week_users']}

📦 **Mahsulotlar:**
• Jami: {stats['total_products']}
• Trend: {stats['trend_products']}
• Aksiyadagi: {stats['promo_products']}
• Yangi: {stats['new_products']}

🛒 **Zakazlar:**
• Jami: {stats['total_orders']}
• Bugun: {stats['today_orders']}
• Bu hafta: {stats['week_orders']}

❤️ **Sevimlilar:** {stats['total_favorites']}
👁 **Ko'rishlar:** {stats['total_views']}

📅 Yangilandi: {datetime.now().strftime('%d.%m.%Y %H:%M')}"""
    
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🔙 Ortga", callback_data="admin:back"))
    
    await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="Markdown")
    await callback.answer()


# --- ADD PROMO ---
@dp.callback_query(F.data == "admin:add_promo")
async def admin_add_promo(callback: types.CallbackQuery, state: FSMContext):
    if not await db.is_admin(callback.from_user.id):
        await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)
        return
    await state.set_state(AddPromoState.product_id)
    await callback.message.answer("🎁 Aksiya qo'shish uchun mahsulot IDsini kiriting:")
    await callback.answer()


@dp.message(AddPromoState.product_id)
async def process_promo_id(message: types.Message, state: FSMContext):
    product_id = message.text.strip()
    product = await db.get_product(product_id)
    
    if not product:
        await message.answer("❌ Mahsulot topilmadi!")
        await state.clear()
        return
    
    await state.update_data(product_id=product_id)
    await state.set_state(AddPromoState.discount)
    await message.answer(f"🔥 **{product['name']}** uchun chegirma foizini kiriting (0-100):", 
                         parse_mode="Markdown")


@dp.message(AddPromoState.discount)
async def process_promo_discount(message: types.Message, state: FSMContext):
    try:
        discount = int(message.text.strip())
        if not 0 <= discount <= 100:
            raise ValueError
        
        data = await state.get_data()
        await state.clear()
        
        await db.update_product(data['product_id'], 'discount', discount)
        await db.update_product(data['product_id'], 'is_promo', True)
        
        await message.answer(
            f"✅ Aksiya qo'shildi! Chegirma: **{discount}%**",
            reply_markup=admin_panel_keyboard(),
            parse_mode="Markdown"
        )
    except:
        await message.answer("❌ Noto'g'ri! 0-100 oralig'ida raqam kiriting:")


# --- SET TREND ---
@dp.callback_query(F.data == "admin:set_trend")
async def admin_set_trend(callback: types.CallbackQuery, state: FSMContext):
    if not await db.is_admin(callback.from_user.id):
        await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)
        return
    await callback.message.answer("🔥 Trendga chiqarish uchun mahsulot IDsini kiriting:")
    await callback.answer()
    # Simplified: would need another state for this


# ═══════════════════════════════════════════
#            HELPER FUNCTIONS
# ═══════════════════════════════════════════
async def send_product(message: types.Message, product: dict):
    """Send product card to user"""
    is_fav = await db.is_favorite(message.from_user.id, product['id'])
    caption = format_product_card(product)
    
    # Save view history for AI recommendations
    await db.add_view_history(message.from_user.id, product['id'])
    
    if product.get('photo'):
        await message.answer_photo(
            product['photo'],
            caption=caption,
            reply_markup=product_keyboard(product['id'], is_fav),
            parse_mode="Markdown"
        )
    else:
        await message.answer(
            caption,
            reply_markup=product_keyboard(product['id'], is_fav),
            parse_mode="Markdown"
        )


async def send_product_to_chat(chat_id: int, product: dict, is_fav: bool = False):
    """Send product card to specific chat"""
    caption = format_product_card(product)
    
    if product.get('photo'):
        await bot.send_photo(
            chat_id,
            product['photo'],
            caption=caption,
            reply_markup=product_keyboard(product['id'], is_fav),
            parse_mode="Markdown"
        )
    else:
        await bot.send_message(
            chat_id,
            caption,
            reply_markup=product_keyboard(product['id'], is_fav),
            parse_mode="Markdown"
        )


# ═══════════════════════════════════════════
#                  MAIN
# ═══════════════════════════════════════════
async def main():
    import aiohttp
    aiohttp.DefaultResolver = aiohttp.ThreadedResolver  # <-- shu qator
    
    print("🚀 bot ishga tushmoqda...")
    await db.init()
    await db.add_admin(config.ADMIN_ID)
    await dp.start_polling(bot)
if __name__ == "__main__":
    asyncio.run(main())
