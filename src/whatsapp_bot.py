from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import time

from astra import Client, Filters

from config import Settings
from database import connect, get_setting, set_setting
from jids import normalize_contact_jid
from minimax_client import MiniMaxClient
from safety import clean_reply, is_sensitive
from style import load_style_samples


class WhatsAppBot:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.llm = MiniMaxClient(settings)

    async def run(self) -> None:
        async with Client(session_id=self.settings.bot_session_id, phone=self.settings.bot_phone) as client:
            @client.on_message(Filters.incoming & Filters.private)
            async def on_message(msg):
                print(f"[event] message chat={getattr(msg, 'chat_id', '')} text={getattr(msg, 'text', '')}")
                await self.handle_message(client, msg)

            await self.bootstrap_seen_messages(client)
            checkin_task = asyncio.create_task(self.checkin_loop(client))
            poll_task = asyncio.create_task(self.message_poll_loop(client))
            try:
                await client.run_forever()
            finally:
                checkin_task.cancel()
                poll_task.cancel()

    async def send_one_checkin(self) -> None:
        async with Client(session_id=self.settings.bot_session_id, phone=self.settings.bot_phone) as client:
            await self.send_checkin(client, reason="manual")

    async def checkin_loop(self, client: Client) -> None:
        while True:
            try:
                await self.maybe_send_scheduled_checkin(client)
            except Exception as exc:
                await self.store_event("error", f"Check-in non inviato: {exc}")
            await asyncio.sleep(60)

    async def message_poll_loop(self, client: Client) -> None:
        poll_seconds = max(self.settings.message_poll_seconds, 2)
        print(f"[poll] interval: {poll_seconds}s")
        await asyncio.sleep(poll_seconds)
        while True:
            try:
                await self.poll_recent_messages(client)
            except Exception as exc:
                await self.store_event("error", f"Polling messaggi fallito: {exc}")
                print(f"[poll] error: {exc}")
            await asyncio.sleep(poll_seconds)

    async def bootstrap_seen_messages(self, client: Client) -> None:
        target_jid = normalize_contact_jid(self.settings.target_jid)
        try:
            messages = await client.chat.fetch_messages(target_jid, limit=30)
        except Exception as exc:
            await self.store_event("error", f"Bootstrap messaggi fallito: {exc}")
            return

        seen = 0
        for msg in messages:
            chat_jid = normalize_contact_jid(getattr(msg, "chat_id", "") or getattr(msg, "chat_jid", ""))
            if chat_jid.endswith("@lid"):
                self.set_target_lid_alias(chat_jid)

            body = str(getattr(msg, "text", "") or getattr(msg, "body", "")).strip()
            message_id = str(getattr(msg, "message_id", "") or getattr(msg, "id", "")).strip()
            if not body or not message_id:
                continue

            direction = "out" if bool(getattr(msg, "from_me", False)) else "in"
            handled_at = "CURRENT_TIMESTAMP" if direction == "in" else "NULL"
            with connect(self.settings) as conn:
                cursor = conn.execute(
                    f"INSERT OR IGNORE INTO messages "
                    f"(wa_message_id, chat_jid, direction, body, handled_at, visible) "
                    f"VALUES (?, ?, ?, ?, {handled_at}, 0)",
                    (message_id, target_jid, direction, body),
                )
                conn.commit()
                seen += cursor.rowcount

        print(f"[bootstrap] loaded {seen} historical messages for context")

    async def poll_recent_messages(self, client: Client) -> None:
        target_jid = normalize_contact_jid(self.settings.target_jid)
        messages = await client.chat.fetch_messages(target_jid, limit=20)
        print(f"[poll] fetched {len(messages)} messages from {target_jid}")

        candidates = []
        for msg in sorted(messages, key=lambda item: getattr(item, "timestamp", 0) or 0):
            chat_jid = normalize_contact_jid(getattr(msg, "chat_id", "") or getattr(msg, "chat_jid", ""))
            if chat_jid.endswith("@lid"):
                self.set_target_lid_alias(chat_jid)

            self.store_message_for_context(msg, target_jid)
            if not bool(getattr(msg, "from_me", False)) and self.is_unhandled_message(msg):
                candidates.append(msg)

        if candidates:
            self.mark_messages_handled(candidates[:-1])
            await self.handle_message(client, candidates[-1])

    def store_message_for_context(self, msg, target_jid: str) -> None:
        body = str(getattr(msg, "text", "") or getattr(msg, "body", "")).strip()
        message_id = str(getattr(msg, "message_id", "") or getattr(msg, "id", "")).strip()
        if not body or not message_id:
            return

        direction = "out" if bool(getattr(msg, "from_me", False)) else "in"
        with connect(self.settings) as conn:
            conn.execute(
                "INSERT OR IGNORE INTO messages (wa_message_id, chat_jid, direction, body, visible) "
                "VALUES (?, ?, ?, ?, 0)",
                (message_id, target_jid, direction, body),
            )
            conn.commit()

    def is_unhandled_message(self, msg) -> bool:
        message_id = str(getattr(msg, "message_id", "") or getattr(msg, "id", "")).strip()
        if not message_id:
            return False

        with connect(self.settings) as conn:
            row = conn.execute(
                "SELECT handled_at FROM messages WHERE wa_message_id = ?",
                (message_id,),
            ).fetchone()

        return row is None or row["handled_at"] is None

    def set_target_lid_alias(self, chat_jid: str) -> None:
        with connect(self.settings) as conn:
            current = get_setting(conn, "target_lid_jid", "")
            if current == chat_jid:
                return
            set_setting(conn, "target_lid_jid", chat_jid)
        print(f"[poll] linked target alias: {chat_jid}")

    def mark_messages_handled(self, messages) -> None:
        message_ids = [
            str(getattr(msg, "message_id", "") or getattr(msg, "id", "")).strip()
            for msg in messages
        ]
        message_ids = [message_id for message_id in message_ids if message_id]
        if not message_ids:
            return

        with connect(self.settings) as conn:
            conn.executemany(
                "UPDATE messages SET handled_at = CURRENT_TIMESTAMP WHERE wa_message_id = ?",
                [(message_id,) for message_id in message_ids],
            )
            conn.commit()

    async def maybe_send_scheduled_checkin(self, client: Client) -> None:
        with connect(self.settings) as conn:
            bot_enabled = get_setting(conn, "bot_enabled", "false") == "true"
            checkin_enabled = get_setting(
                conn,
                "checkin_enabled",
                str(self.settings.checkin_enabled).lower(),
            ) == "true"
            interval_minutes = int(
                get_setting(conn, "checkin_interval_minutes", self.settings.checkin_interval_minutes)
            )
            last_checkin_epoch = self.get_last_checkin_epoch(conn)

        if not bot_enabled or not checkin_enabled:
            return

        interval_seconds = max(interval_minutes, 1) * 60
        if time.time() - last_checkin_epoch >= interval_seconds:
            await self.send_checkin(client, reason="scheduled")

    def get_last_checkin_epoch(self, conn) -> float:
        configured = float(get_setting(conn, "last_checkin_epoch", "0") or 0)
        row = conn.execute(
            "SELECT created_at FROM messages "
            "WHERE chat_jid = ? AND direction = 'out' "
            "ORDER BY id DESC LIMIT 1",
            (normalize_contact_jid(self.settings.target_jid),),
        ).fetchone()

        if not row:
            return configured

        db_epoch = sqlite_timestamp_to_epoch(row["created_at"])
        return max(configured, db_epoch)

    async def send_checkin(self, client: Client, reason: str) -> None:
        with connect(self.settings) as conn:
            fixed_text = get_setting(conn, "checkin_text", self.settings.checkin_text).strip()
            recent = [
                f"{row['direction']}: {row['body']}"
                for row in conn.execute(
                    "SELECT direction, body FROM messages WHERE chat_jid = ? ORDER BY id DESC LIMIT 10",
                    (normalize_contact_jid(self.settings.target_jid),),
                ).fetchall()
            ][::-1]

        if fixed_text:
            text = fixed_text
        else:
            style_samples = load_style_samples(
                self.settings.style_samples_path,
                self.settings.style_author_name,
            )
            text = clean_reply(await self.llm.generate_checkin(recent, style_samples))
            text = improve_plain_checkin(text)

        if not text:
            text = "Ciao, come stai?"

        target_jid = normalize_contact_jid(self.settings.target_jid)
        sent = await client.send_message(target_jid, text)
        message_id = str(getattr(sent, "message_id", "") or getattr(sent, "id", ""))

        with connect(self.settings) as conn:
            if message_id:
                conn.execute(
                    "INSERT OR IGNORE INTO messages "
                    "(wa_message_id, chat_jid, direction, body, handled_at, visible) "
                    "VALUES (?, ?, 'out', ?, CURRENT_TIMESTAMP, 1)",
                    (message_id, target_jid, text),
                )
            else:
                conn.execute(
                    "INSERT INTO messages (chat_jid, direction, body, handled_at, visible) "
                    "VALUES (?, 'out', ?, CURRENT_TIMESTAMP, 1)",
                    (target_jid, text),
                )
            conn.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES ('last_checkin_epoch', ?)",
                (str(time.time()),),
            )
            conn.execute(
                "INSERT INTO events (level, message) VALUES (?, ?)",
                ("info", f"Check-in {reason} inviato."),
            )
            conn.commit()

    async def handle_message(self, client: Client, msg) -> None:
        chat_jid = normalize_contact_jid(getattr(msg, "chat_id", "") or getattr(msg, "chat_jid", ""))
        target_jid = normalize_contact_jid(self.settings.target_jid)
        with connect(self.settings) as conn:
            target_lid_jid = normalize_contact_jid(get_setting(conn, "target_lid_jid", ""))

        accepted_jids = {target_jid}
        if target_lid_jid:
            accepted_jids.add(target_lid_jid)

        if chat_jid not in accepted_jids:
            print(f"[message] ignored chat={chat_jid}, accepted={', '.join(sorted(accepted_jids))}")
            return

        body = str(getattr(msg, "text", "") or getattr(msg, "body", "")).strip()
        if not body:
            print(f"[message] ignored empty body from {chat_jid}")
            return

        message_id = str(getattr(msg, "message_id", "") or getattr(msg, "id", "")).strip()
        from_me = bool(getattr(msg, "from_me", False))
        if from_me:
            return

        print(f"[message] incoming from target: {body}")

        with connect(self.settings) as conn:
            cursor = conn.execute(
                "INSERT OR IGNORE INTO messages (wa_message_id, chat_jid, direction, body) "
                "VALUES (?, ?, 'in', ?)",
                (message_id or None, target_jid, body),
            )
            conn.commit()
            if cursor.rowcount == 0:
                row = conn.execute(
                    "SELECT id, handled_at FROM messages WHERE wa_message_id = ?",
                    (message_id,),
                ).fetchone()
                if row and row["handled_at"]:
                    print(f"[message] already handled: {message_id}")
                    return
                source_id = row["id"] if row else None
            else:
                source_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]

            if not source_id:
                print(f"[message] could not claim message: {message_id}")
                return

            claim = conn.execute(
                "UPDATE messages SET handled_at = 'PROCESSING' "
                "WHERE id = ? AND handled_at IS NULL",
                (source_id,),
            )
            conn.commit()
            if claim.rowcount == 0:
                print(f"[message] already claimed: {message_id}")
                return

            mode = get_setting(conn, "approval_mode", self.settings.approval_mode)
            bot_enabled = get_setting(conn, "bot_enabled", "false") == "true"
            recent = [
                f"{row['direction']}: {row['body']}"
                for row in conn.execute(
                    "SELECT direction, body FROM messages WHERE chat_jid = ? ORDER BY id DESC LIMIT 10",
                    (target_jid,),
                ).fetchall()
            ][::-1]

        if not bot_enabled:
            with connect(self.settings) as conn:
                conn.execute(
                    "UPDATE messages SET handled_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (source_id,),
                )
                conn.commit()
            await self.store_event("info", "Messaggio ricevuto, bot disabilitato.")
            print("[message] bot disabled, not replying")
            return

        style_samples = load_style_samples(
            self.settings.style_samples_path,
            self.settings.style_author_name,
        )

        if is_sensitive(body):
            reply = "Ma chiamami appena puoi, ok? ti tengo il telefono vicino"
        else:
            reply = clean_reply(await self.llm.generate_reply(body, recent, style_samples))

        if not reply:
            with connect(self.settings) as conn:
                conn.execute(
                    "UPDATE messages SET handled_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (source_id,),
                )
                conn.execute(
                    "INSERT INTO events (level, message) VALUES (?, ?)",
                    ("warning", "Risposta MiniMax vuota: messaggio non inviato."),
                )
                conn.commit()
            print("[reply] empty reply skipped")
            return

        with connect(self.settings) as conn:
            conn.execute(
                "INSERT INTO drafts (source_message_id, chat_jid, prompt, response, status) "
                "VALUES (?, ?, ?, ?, ?)",
                (source_id, target_jid, body, reply, "pending" if mode != "auto" else "sent"),
            )
            if source_id:
                conn.execute(
                    "UPDATE messages SET handled_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (source_id,),
                )
            conn.commit()

        if mode == "auto":
            sent = await client.send_message(target_jid, reply)
            sent_id = str(getattr(sent, "message_id", "") or getattr(sent, "id", "")).strip()
            with connect(self.settings) as conn:
                if sent_id:
                    conn.execute(
                        "INSERT OR IGNORE INTO messages "
                        "(wa_message_id, chat_jid, direction, body, handled_at, visible) "
                        "VALUES (?, ?, 'out', ?, CURRENT_TIMESTAMP, 1)",
                        (sent_id, target_jid, reply),
                    )
                else:
                    conn.execute(
                        "INSERT INTO messages (chat_jid, direction, body, handled_at, visible) "
                        "VALUES (?, 'out', ?, CURRENT_TIMESTAMP, 1)",
                        (target_jid, reply),
                    )
                conn.commit()
            print(f"[reply] sent: {reply}")
        else:
            print(f"[reply] draft saved ({mode}): {reply}")

    async def store_event(self, level: str, message: str) -> None:
        with connect(self.settings) as conn:
            conn.execute("INSERT INTO events (level, message) VALUES (?, ?)", (level, message))
            conn.commit()


def improve_plain_checkin(text: str) -> str:
    plain = text.strip().casefold().strip(" .!?")
    too_plain = {
        "ciao, come stai",
        "ciao come stai",
        "come stai",
        "ciao ma, come stai",
        "ciao, come stai",
    }
    if plain in too_plain:
        return "Ma tutto bene oggi?"
    return text


def sqlite_timestamp_to_epoch(value: str) -> float:
    if not value:
        return 0
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return 0
    return parsed.replace(tzinfo=timezone.utc).timestamp()
