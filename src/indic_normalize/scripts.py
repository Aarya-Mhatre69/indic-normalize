"""Unicode script detection for Indic text (stdlib only)."""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from enum import Enum


class Script(str, Enum):  # noqa: UP042 (StrEnum needs py3.11; floor is 3.10)
    """Scripts distinguished by :func:`detect_script`."""

    LATIN = "LATIN"
    DEVANAGARI = "DEVANAGARI"
    BENGALI = "BENGALI"
    GURMUKHI = "GURMUKHI"
    GUJARATI = "GUJARATI"
    ODIA = "ODIA"
    TAMIL = "TAMIL"
    TELUGU = "TELUGU"
    KANNADA = "KANNADA"
    MALAYALAM = "MALAYALAM"
    OTHER = "OTHER"
    MIXED = "MIXED"
    NONE = "NONE"


@dataclass(frozen=True)
class ScriptSpan:
    """A contiguous run of text attributed to a single script."""

    script: Script
    start: int
    end: int
    text: str


_INDIC_BLOCKS: tuple[tuple[int, int, Script], ...] = (
    (0x0900, 0x097F, Script.DEVANAGARI),
    (0x0980, 0x09FF, Script.BENGALI),
    (0x0A00, 0x0A7F, Script.GURMUKHI),
    (0x0A80, 0x0AFF, Script.GUJARATI),
    (0x0B00, 0x0B7F, Script.ODIA),
    (0x0B80, 0x0BFF, Script.TAMIL),
    (0x0C00, 0x0C7F, Script.TELUGU),
    (0x0C80, 0x0CFF, Script.KANNADA),
    (0x0D00, 0x0D7F, Script.MALAYALAM),
)


def _letter_script(ch: str) -> Script | None:
    """Script of ``ch`` if it is a letter, else ``None`` (common/inherited)."""
    if not unicodedata.category(ch).startswith("L"):
        return None
    cp = ord(ch)
    for lo, hi, script in _INDIC_BLOCKS:
        if lo <= cp <= hi:
            return script
    if unicodedata.name(ch, "").startswith("LATIN"):
        return Script.LATIN
    return Script.OTHER


def detect_script(text: str) -> Script:
    """Return the single script of ``text``'s letters, MIXED if several, NONE if none."""
    found: Script | None = None
    for ch in text:
        script = _letter_script(ch)
        if script is None:
            continue
        if found is None:
            found = script
        elif script is not found:
            return Script.MIXED
    return Script.NONE if found is None else found


def script_spans(text: str) -> list[ScriptSpan]:
    """Split ``text`` into contiguous single-script runs covering the whole string.

    Only letters decide a run's script. Non-letters (digits, spaces, punctuation,
    danda, combining marks, joiners) join the preceding run; any before the first
    letter join the first run. Text with no letters yields one ``NONE`` span; empty
    text yields ``[]``.
    """
    if not text:
        return []
    spans: list[ScriptSpan] = []
    current: Script | None = None
    run_start = 0
    for i, ch in enumerate(text):
        script = _letter_script(ch)
        if script is None:
            continue
        if current is None:
            current = script
        elif script is not current:
            spans.append(ScriptSpan(current, run_start, i, text[run_start:i]))
            current = script
            run_start = i
    spans.append(ScriptSpan(current or Script.NONE, run_start, len(text), text[run_start:]))
    return spans
