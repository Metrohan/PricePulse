"""List joined Telegram channels and supergroups with their marked (-100...) IDs.

Run inside the listener container (stop the running listener first to avoid
SQLite session lock):
    just list-channels
"""
import asyncio

from telethon import TelegramClient

from config import load_config


async def list_channels() -> None:
    cfg = load_config()
    client = TelegramClient(cfg.session_path, cfg.telethon_api_id, cfg.telethon_api_hash)
    await client.connect()
    try:
        if not await client.is_user_authorized():
            print("Not logged in. Run `just telegram-login` first.")
            return

        print(f"{'CHANNEL ID':<18} {'USERNAME':<24} {'TYPE':<8} NAME")
        print("-" * 76)
        count = 0
        async for dialog in client.iter_dialogs():
            if not dialog.is_channel:
                continue
            username = getattr(dialog.entity, "username", None) or "-"
            kind = "channel" if getattr(dialog.entity, "broadcast", False) else "group"
            print(f"{dialog.id:<18} {username:<24} {kind:<8} {dialog.name}")
            count += 1
        print(f"\nTotal: {count} channel(s)/group(s)")
    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(list_channels())
