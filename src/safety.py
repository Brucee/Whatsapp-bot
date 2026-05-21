SENSITIVE_WORDS = {
    "aiuto",
    "ambulanza",
    "chiamami",
    "dolore",
    "emergenza",
    "ospedale",
    "sto male",
    "urgente",
}


def is_sensitive(text: str) -> bool:
    normalized = text.casefold()
    return any(word in normalized for word in SENSITIVE_WORDS)


def clean_reply(text: str) -> str:
    return " ".join(text.strip().split())
