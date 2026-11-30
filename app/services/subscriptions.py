from typing import Any

import asyncpg
from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest


async def check_user_subscriptions(
    bot: Bot, pool: asyncpg.Pool, user: Any
) -> list[asyncpg.Record]:
    """Return active channels the user has not joined and persist each check."""
    channels = await pool.fetch(
        """SELECT id, title, telegram_chat_id, invite_url
           FROM channels WHERE is_active = TRUE ORDER BY id"""
    )
    missing: list[asyncpg.Record] = []

    for channel in channels:
        is_member = False
        try:
            member = await bot.get_chat_member(
                chat_id=channel["telegram_chat_id"], user_id=user.id
            )
            is_member = member.status in {"creator", "administrator", "member"} or bool(
                getattr(member, "is_member", False)
            )
        except TelegramBadRequest:
            # Telegram reports users who are not in a channel as a bad request.
            is_member = False

        await pool.execute(
            """INSERT INTO user_channel_checks (user_id, channel_id, is_member, checked_at)
               VALUES ($1, $2, $3, NOW())
               ON CONFLICT (user_id, channel_id) DO UPDATE
               SET is_member = EXCLUDED.is_member, checked_at = NOW()""",
            user.id,
            channel["id"],
            is_member,
        )
        if not is_member:
            missing.append(channel)

    return missing


async def upsert_telegram_user(pool: asyncpg.Pool, user: Any) -> None:
    await pool.execute(
        """INSERT INTO app_users (id, username, first_name, language_code)
           VALUES ($1, $2, $3, COALESCE($4, 'ar'))
           ON CONFLICT (id) DO UPDATE SET
             username = EXCLUDED.username,
             first_name = EXCLUDED.first_name,
             language_code = EXCLUDED.language_code,
             updated_at = NOW()""",
        user.id,
        user.username,
        user.first_name,
        user.language_code,
    )
