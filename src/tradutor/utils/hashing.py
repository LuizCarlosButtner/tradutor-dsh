import hashlib


def compute_hash(
    text: str,
    source: str,
    target: str,
    profile: str = "",
    glossary_version: str = "",
) -> str:
    payload = f"{text}\x00{source}\x00{target}\x00{profile}\x00{glossary_version}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
