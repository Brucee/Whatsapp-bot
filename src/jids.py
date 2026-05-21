def normalize_contact_jid(jid: str) -> str:
    value = str(jid or "").strip()
    if not value:
        return ""

    if "@" not in value:
        return f"{only_digits(value)}@s.whatsapp.net"

    local, domain = value.split("@", 1)
    if domain in {"c.us", "s.whatsapp.net"}:
        return f"{only_digits(local)}@s.whatsapp.net"
    return value


def only_digits(value: str) -> str:
    return "".join(ch for ch in value if ch.isdigit())
