import re
import unicodedata
from typing import Optional

HTML_TAG_RE = re.compile(r"<[^>]+>")

def strip_html(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    text = HTML_TAG_RE.sub("", value)
    text = text.strip()
    return text or None

def normalize_name(name: str) -> str:
    normalized = unicodedata.normalize('NFKD', name.lower())
    normalized = ''.join(c for c in normalized if c.isalnum())
    return normalized


