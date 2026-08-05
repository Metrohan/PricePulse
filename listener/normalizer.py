"""
Text normalization pipeline (ADR-003).

Used both when storing match rules and when evaluating messages in the listener.
Both sides must call normalize() with the same function to guarantee consistent matching.

Pipeline: NFKC → Turkish char map → lowercase → punctuation strip → whitespace collapse
"""
import re
import unicodedata

# Turkish upper→lower map. Python's str.lower() gets I→i (wrong for Turkish).
# The correct mappings: İ→i, I→ı, Ğ→ğ, Ş→ş, Ü→ü, Ö→ö, Ç→ç
_TURKISH_UPPER = str.maketrans("İIĞŞÜÖÇ", "iığşüöç")

# Non-alphanumeric, non-space → space (keeps Unicode letters and digits)
_PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)
_SPACE_RE = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Return the canonical form of text used for rule matching."""
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(_TURKISH_UPPER)
    text = text.lower()
    text = _PUNCT_RE.sub(" ", text)
    text = _SPACE_RE.sub(" ", text).strip()
    return text
