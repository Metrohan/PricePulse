"""
Telegram Bot command and callback handlers.

Supports:
- /start <token>   : Telegram account linking
- /liste           : List active tracked products
- /ekle <name>     : Create a tracked product with an initial include rule
- /duraklat <arg>  : Pause an active product by list number or name
- Inline button    : pause:<product_uuid> callback on match notifications
"""
import logging
import uuid
from typing import Optional

import httpx
from telethon import events

from db import get_session
from models import MatchRule, RuleType, TrackedProduct, User
from normalizer import normalize

logger = logging.getLogger(__name__)


async def handle_start(
    event,
    bot_internal_url: str,
    bot_internal_secret: str,
    post=None,
) -> None:
    """Verify a /start token with the internal API and answer the user."""
    token = event.pattern_match.group(1).strip()
    chat_id = event.chat_id

    if not token:
        await event.respond(
            "Merhaba! PricePulse hesabınızı bağlamak için web panelinden bağlantı linki alın.\n\n"
            "Bağlıysanız kullanabileceğiniz komutlar:\n"
            "/liste — aktif ürünlerin\n"
            "/ekle <ürün adı> — hızlı takip ekle\n"
            "/duraklat <no veya ad> — takibi duraklat"
        )
        return

    try:
        if post is None:
            async with httpx.AsyncClient(timeout=10) as client:
                res = await client.post(
                    f"{bot_internal_url}/internal/telegram/verify-link",
                    json={"token": token, "chat_id": chat_id},
                    headers={"x-internal-secret": bot_internal_secret},
                )
        else:
            res = await post(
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


def _find_linked_user(db, chat_id: int) -> Optional[User]:
    return (
        db.query(User)
        .filter(User.telegram_chat_id == chat_id, User.is_active.is_(True))
        .first()
    )


async def handle_list_command(event, session_factory) -> None:
    with get_session(session_factory) as db:
        user = _find_linked_user(db, event.chat_id)
        if not user:
            await event.respond("Önce web panelinden Telegram hesabını bağlamalısın.")
            return
        products = (
            db.query(TrackedProduct)
            .filter(TrackedProduct.user_id == user.id, TrackedProduct.is_active.is_(True))
            .order_by(TrackedProduct.name.asc())
            .all()
        )
        if not products:
            await event.respond("Aktif takip edilen ürün yok. `/ekle RTX 4060` ile ekleyebilirsin.")
            return
        lines = ["Aktif takiplerin:"] + [
            f"{idx}. {p.name}" for idx, p in enumerate(products, start=1)
        ]
        lines.append("\nDuraklatmak için: /duraklat <numara>")
        await event.respond("\n".join(lines))


async def handle_add_command(event, session_factory) -> None:
    raw_name = event.pattern_match.group(1).strip()
    if not raw_name:
        await event.respond("Kullanım: /ekle <ürün adı> (örn: /ekle RTX 4060)")
        return
    normalized_keyword = normalize(raw_name)
    if not normalized_keyword:
        await event.respond("Geçerli bir anahtar kelime girin.")
        return

    with get_session(session_factory) as db:
        user = _find_linked_user(db, event.chat_id)
        if not user:
            await event.respond("Önce web panelinden Telegram hesabını bağlamalısın.")
            return
        product = TrackedProduct(
            id=uuid.uuid4(),
            user_id=user.id,
            name=raw_name[:255],
            is_active=True,
        )
        db.add(product)
        db.flush()
        db.add(
            MatchRule(
                id=uuid.uuid4(),
                product_id=product.id,
                rule_type=RuleType.include,
                value=normalized_keyword,
            )
        )
        db.commit()
        await event.respond(
            f"Takibe alındı: {product.name}\n"
            f"Otomatik 'içermeli' kuralı eklendi: {normalized_keyword}"
        )


async def handle_pause_command(event, session_factory) -> None:
    arg = event.pattern_match.group(1).strip()
    if not arg:
        await event.respond("Kullanım: /duraklat <numara veya ürün adı> (listeyi görmek için /liste)")
        return

    with get_session(session_factory) as db:
        user = _find_linked_user(db, event.chat_id)
        if not user:
            await event.respond("Önce web panelinden Telegram hesabını bağlamalısın.")
            return
        products = (
            db.query(TrackedProduct)
            .filter(TrackedProduct.user_id == user.id, TrackedProduct.is_active.is_(True))
            .order_by(TrackedProduct.name.asc())
            .all()
        )
        target: Optional[TrackedProduct] = None
        if arg.isdigit():
            idx = int(arg) - 1
            if 0 <= idx < len(products):
                target = products[idx]
        else:
            needle = normalize(arg)
            for p in products:
                if normalize(p.name) == needle:
                    target = p
                    break
        if target is None:
            await event.respond("Eşleşen aktif ürün bulunamadı. /liste ile numaralara bakabilirsin.")
            return
        target.is_active = False
        db.commit()
        await event.respond(f"Takip duraklatıldı: {target.name}")


async def handle_pause_callback(event, session_factory) -> None:
    raw_id = event.pattern_match.group(1).decode("utf-8", errors="ignore")
    try:
        product_id = uuid.UUID(raw_id)
    except ValueError:
        await event.answer("Geçersiz ürün.", alert=True)
        return

    with get_session(session_factory) as db:
        user = _find_linked_user(db, event.chat_id)
        if not user:
            await event.answer("Hesap bağlı değil.", alert=True)
            return
        product = (
            db.query(TrackedProduct)
            .filter(TrackedProduct.id == product_id, TrackedProduct.user_id == user.id)
            .first()
        )
        if not product:
            await event.answer("Ürün bulunamadı.", alert=True)
            return
        if not product.is_active:
            await event.answer("Zaten duraklatılmış.")
            return
        product.is_active = False
        db.commit()
        await event.answer(f"Duraklatıldı: {product.name}")
        await event.respond(f"⏸ Takip duraklatıldı: {product.name}")


def register_bot_handlers(
    bot_client,
    bot_internal_url: str,
    bot_internal_secret: str,
    session_factory=None,
) -> None:
    @bot_client.on(events.NewMessage(pattern=r"^/start ?(.*)"))
    async def on_start(event) -> None:
        await handle_start(event, bot_internal_url, bot_internal_secret)

    if session_factory is None:
        return

    @bot_client.on(events.NewMessage(pattern=r"^/liste\b"))
    async def on_list(event) -> None:
        await handle_list_command(event, session_factory)

    @bot_client.on(events.NewMessage(pattern=r"^/ekle(?:@[\w_]+)?(?:\s+(.*))?$"))
    async def on_add(event) -> None:
        await handle_add_command(event, session_factory)

    @bot_client.on(events.NewMessage(pattern=r"^/duraklat(?:@[\w_]+)?(?:\s+(.*))?$"))
    async def on_pause(event) -> None:
        await handle_pause_command(event, session_factory)

    @bot_client.on(events.CallbackQuery(pattern=rb"^pause:(.+)$"))
    async def on_pause_callback(event) -> None:
        await handle_pause_callback(event, session_factory)
