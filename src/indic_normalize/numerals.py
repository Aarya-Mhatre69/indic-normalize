"""Digit normalisation: any Unicode decimal digit to ASCII 0-9."""

from __future__ import annotations

import unicodedata


def normalize_numerals(text: str) -> str:
    """Map every Unicode ``Nd`` digit to its ASCII equivalent; leave all else unchanged."""
    if text.isascii():
        return text
    return "".join(
        str(unicodedata.decimal(ch)) if unicodedata.category(ch) == "Nd" else ch for ch in text
    )
