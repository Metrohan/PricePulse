"""Interactive QR code login for the Telethon user session.

Run inside the listener container:
    just telegram-login

Saves the authenticated session to SESSION_PATH (default /app/session/user.session).
"""
import asyncio
import getpass

import qrcode
from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError

from config import load_config


async def qr_login() -> None:
    cfg = load_config()
    if not cfg.telethon_api_id or not cfg.telethon_api_hash:
        raise RuntimeError(
            "TELEGRAM_API_ID and TELEGRAM_API_HASH must be set in .env before logging in."
        )

    client = TelegramClient(cfg.session_path, cfg.telethon_api_id, cfg.telethon_api_hash)
    await client.connect()
    try:
        if await client.is_user_authorized():
            me = await client.get_me()
            print(f"Already authorized as {me.first_name} (@{me.username or '-'}).")
            return

        qr = await client.qr_login()
        while True:
            code = qrcode.QRCode(border=1)
            code.add_data(qr.url)
            code.make(fit=True)
            code.print_ascii(invert=True)
            print("\nScan with Telegram -> Settings -> Devices -> Link Desktop Device...")
            try:
                await qr.wait(timeout=45)
                break
            except asyncio.TimeoutError:
                print("QR expired, generating a fresh code...")
                await qr.recreate()
            except SessionPasswordNeededError:
                password = getpass.getpass("Telegram 2FA password: ")
                await client.sign_in(password=password)
                break

        me = await client.get_me()
        print(f"Login successful: {me.first_name} (@{me.username or '-'})")
    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(qr_login())
