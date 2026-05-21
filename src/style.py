from __future__ import annotations

import re
from pathlib import Path


WHATSAPP_LINE_RE = re.compile(r"^\[\d{1,2}:\d{2}, \d{2}/\d{2}/\d{4}\] ([^:]+): (.*)$")


def load_style_samples(path: Path, author: str, max_chars: int = 6000) -> str:
    raw = path.read_text(encoding="utf-8")
    messages = extract_author_messages(raw, author)
    if not messages:
        return raw[-max_chars:]

    clean = "\n".join(messages)
    return clean[-max_chars:]


def extract_author_messages(raw: str, author: str) -> list[str]:
    messages: list[str] = []
    current_author = ""
    current_parts: list[str] = []

    def flush() -> None:
        if current_author == author and current_parts:
            text = "\n".join(current_parts).strip()
            if text:
                messages.append(text)

    for line in raw.splitlines():
        match = WHATSAPP_LINE_RE.match(line)
        if match:
            flush()
            current_author = match.group(1).strip()
            current_parts = [match.group(2).strip()]
            continue

        if current_parts:
            current_parts.append(line.strip())

    flush()
    return messages
