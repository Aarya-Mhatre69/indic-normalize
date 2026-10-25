"""Text cleaning for NLP pipelines."""

from __future__ import annotations

import re
import unicodedata

from indic_normalize.numerals import normalize_numerals

_ALWAYS_ZERO_WIDTH = re.compile("[​﻿⁠]")
_JOINERS = "‌‍"
# Precomposed nukta letters (composition exclusions) that NFC would otherwise decompose.
_PRECOMPOSED_NUKTA = re.compile("([क़-य़ড়ঢ়য়ਲ਼ਸ਼ਖ਼-ਜ਼ਫ਼ଡ଼ଢ଼])")
_WHITESPACE = re.compile(r"\s+")


def _is_indic_letter_or_mark(ch: str) -> bool:
    return 0x0900 <= ord(ch) <= 0x0D7F and unicodedata.category(ch)[0] in "LM"


def _strip_stray_joiners(text: str) -> str:
    """Drop ZWNJ/ZWJ unless a neighbouring (non-joiner) char is an Indic letter/mark."""
    if not any(j in text for j in _JOINERS):
        return text
    out: list[str] = []
    n = len(text)
    i = 0
    while i < n:
        if text[i] not in _JOINERS:
            out.append(text[i])
            i += 1
            continue
        j = i
        while j < n and text[j] in _JOINERS:
            j += 1
        before = text[i - 1] if i > 0 else ""
        after = text[j] if j < n else ""
        if (before and _is_indic_letter_or_mark(before)) or (
            after and _is_indic_letter_or_mark(after)
        ):
            out.append(text[i:j])
        i = j
    return "".join(out)


def _nfc_keep_nukta(text: str) -> str:
    parts = _PRECOMPOSED_NUKTA.split(text)
    return "".join(p if idx % 2 else unicodedata.normalize("NFC", p) for idx, p in enumerate(parts))


def clean_for_nlp(text: str, *, keep_joiners: bool = True, fold_nukta: bool = True) -> str:
    """Normalise ``text`` for downstream NLP; idempotent.

    Removes zero-width spaces/BOM/word-joiner, optionally ZWNJ/ZWJ, applies NFC,
    optionally keeps precomposed nukta letters, maps digits to ASCII and collapses
    whitespace.
    """
    text = _ALWAYS_ZERO_WIDTH.sub("", text)
    if keep_joiners:
        text = _strip_stray_joiners(text)
    else:
        text = text.replace("‌", "").replace("‍", "")
    # NFC (run after removals so it stays idempotent). Unicode NFC already decomposes
    # U+0958-U+095F into base + nukta, which is exactly the fold_nukta=True behaviour.
    text = unicodedata.normalize("NFC", text) if fold_nukta else _nfc_keep_nukta(text)
    text = normalize_numerals(text)
    return _WHITESPACE.sub(" ", text).strip()
