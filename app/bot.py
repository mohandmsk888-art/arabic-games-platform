import asyncio
import logging

import asyncpg
from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    WebAppInfo,
)

from app.core.config import settings
from app.services.subscriptions import check_user_subscriptions, upsert_telegram_user

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def subscription_keyboard(channels: list[asyncpg.Record]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"اشترك في {channel['title']}", url=channel["invite_url"])]
        for channel in channels
    ]
    rows.append([InlineKeyboardButton(text="تحقّق من الاشتراك", callback_data="verify_subscription")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def mini_app_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text="افتح منصة الألعاب 🎮",
                    web_app=WebAppInfo(url=settings.web_app_url),
                )
            ]
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


async def show_subscription_gate(message: Message, bot: Bot, pool: asyncpg.Pool) -> bool:
    if message.from_user is None:
        return False
    await upsert_telegram_user(pool, message.from_user)
    is_banned = await pool.fetchval(
        "SELECT is_banned FROM app_users WHERE id = $1", message.from_user.id
    )
    if is_banned:
        await message.answer("تم إيقاف حسابك عن استخدام المنصة. إذا كنت ترى أن هذا خطأ فتواصل مع الإدارة.")
        return False
    missing = await check_user_subscriptions(bot, pool, message.from_user)
    if missing:
        await message.answer(
            "للبدء، اشترك مجاناً في جميع القنوات التالية، ثم اضغط «تحقّق من الاشتراك»:",
            reply_markup=subscription_keyboard(missing),
        )
        return False
    return True


async def start_handler(message: Message, bot: Bot, pool: asyncpg.Pool) -> None:
    if await show_subscription_gate(message, bot, pool):
        await message.answer(
            "أهلاً بك في منصة الألعاب العربية!\n"
            "اضغط الزر أدناه لفتح المنصة، أو استخدم /play لعرض الألعاب المتاحة.",
            reply_markup=mini_app_keyboard(),
        )


async def play_handler(message: Message, bot: Bot, pool: asyncpg.Pool) -> None:
    if not await show_subscription_gate(message, bot, pool):
        return
    games = await pool.fetch(
        "SELECT name_ar FROM games WHERE is_active = TRUE ORDER BY sort_order, id"
    )
    if not games:
        await message.answer("لا توجد ألعاب مفعّلة حالياً. حاول لاحقاً.", reply_markup=mini_app_keyboard())
        return
    game_list = "\n".join(f"{index}. {game['name_ar']}" for index, game in enumerate(games, 1))
    await message.answer(
        "الألعاب المتاحة حالياً:\n" + game_list + "\n\n"
        "اضغط الزر أدناه لفتح منصة الألعاب.",
        reply_markup=mini_app_keyboard(),
    )


async def verify_handler(callback: CallbackQuery, bot: Bot, pool: asyncpg.Pool) -> None:
    if callback.from_user is None or not isinstance(callback.message, Message):
        await callback.answer()
        return
    await upsert_telegram_user(pool, callback.from_user)
    missing = await check_user_subscriptions(bot, pool, callback.from_user)
    if missing:
        await callback.answer("لم يكتمل الاشتراك في جميع القنوات بعد.", show_alert=True)
        try:
            await callback.message.edit_reply_markup(
                reply_markup=subscription_keyboard(missing)
            )
        except TelegramBadRequest:
            pass
        return
    await callback.answer("تم التحقق بنجاح!")
    await callback.message.answer(
        "تم التحقق من اشتراكك. أهلاً بك! اضغط الزر أدناه لفتح المنصة.",
        reply_markup=mini_app_keyboard(),
    )


async def main() -> None:
    if not settings.telegram_bot_token:
        raise RuntimeError("Set TELEGRAM_BOT_TOKEN in your .env file before starting the bot")
    if not settings.database_url:
        raise RuntimeError("Set DATABASE_URL in your .env file before starting the bot")
    if not settings.web_app_url.startswith("https://"):
        raise RuntimeError("WEB_APP_URL must use HTTPS for Telegram Mini Apps")

    pool = await asyncpg.create_pool(
        dsn=settings.database_url,
        min_size=1,
        max_size=5,
        command_timeout=30,
        server_settings={"application_name": "arabic-games-telegram-bot"},
    )
    bot = Bot(token=settings.telegram_bot_token)
    dispatcher = Dispatcher()
    dispatcher.message.register(start_handler, Command("start"))
    dispatcher.message.register(play_handler, Command("play"))
    dispatcher.callback_query.register(verify_handler, F.data == "verify_subscription")

    try:
        logger.info("Telegram bot is starting")
        await dispatcher.start_polling(bot, pool=pool)
    finally:
        await bot.session.close()
        await pool.close()


if __name__ == "__main__":
    asyncio.run(main())
