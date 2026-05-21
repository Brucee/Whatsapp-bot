import argparse
import asyncio

from config import get_settings
from database import init_db
from style import load_style_samples


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["init-db", "preview-style", "run", "send-checkin"])
    args = parser.parse_args()

    settings = get_settings()

    if args.command == "init-db":
        init_db(settings)
        print(f"Database initialized at {settings.sqlite_path}")
        return

    if args.command == "preview-style":
        print(load_style_samples(settings.style_samples_path, settings.style_author_name))
        return

    if args.command in {"run", "send-checkin"}:
        from whatsapp_bot import WhatsAppBot

    if args.command == "send-checkin":
        asyncio.run(WhatsAppBot(settings).send_one_checkin())
        return

    if args.command == "run":
        asyncio.run(WhatsAppBot(settings).run())


if __name__ == "__main__":
    main()
