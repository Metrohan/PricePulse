"""
Telegram Bot command handlers.

The bot client handles /start <token> for Telegram account linking (ISS-007).
Notification sending (ISS-010) will also live here.
"""
import logging

import httpx
from telethon import events

logger = logging.getLogger(__name__)


def register_bot_handlers(bot_client, bot_internal_url: str, bot_internal_secret: str) -> None:
    @bot_client.on(events.NewMessage(pattern=r"^/start ?(.*)"))
    async def handle_start(event) -> None:
        token = event.pattern_match.group(1).strip()
        chat_id = event.chat_id

        if not token:
            await event.respond(
                "Merhaba! Telegram hesabınızı bağlamak için web panelinden bağlantı linki alın."
            )
            return

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                res = await client.post(
                    f"{bot_internal_url}/internal/telegram/verify-link",
                    json={"token": token, "chat_id": chat_id},
                    headers={"x-internal-secret": bot_internal_secret},
                )

            if res.status_code == 200:
                username = res.json().get("username", "")
                await event.respond(
                    f"Hesabınız başarıyla bağlandı. Hoşgeldiniz, {username}! "
                    "Artık eşleşen ürünler için bildirim alacaksınız."
                )
            else:
                await event.respond(
                    "Bağlantı linki geçersiz veya süresi dolmuş. Panelden yeni bir link alın."
                )
        except httpx.RequestError as exc:
            logger.error("Bot verify-link request failed: %s", exc)
            await event.respond("Bir hata oluştu, lütfen tekrar deneyin.")
