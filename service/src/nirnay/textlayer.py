"""PDF text-layer extraction with line bounding boxes, plus a Devanagari corruption check.

Why the check exists: many GR PDFs are exported from Word with Devanagari fonts whose
ToUnicode maps are broken. The text layer then *looks* like Marathi but is wrong
(``शासन निर्णय`` comes out as ``शासि निर्गय``, ``दिनांक`` as ``नदिाांक``). Trusting it would
silently store wrong data, so every page gets a verdict and bad pages go to OCR.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

import pypdfium2 as pdfium

BBox = tuple[float, float, float, float]  # x0, y0, x1, y1 in PDF points, origin top-left


@dataclass
class Line:
    text: str
    bbox: BBox


@dataclass
class Page:
    number: int  # 1-based
    width: float
    height: float
    lines: list[Line] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(line.text for line in self.lines)


class Verdict(str, Enum):  # noqa: UP042
    OK = "ok"  # text layer is trustworthy
    CORRUPT = "corrupt"  # Devanagari present but mis-mapped -> OCR
    EMPTY = "empty"  # no usable text (scanned page) -> OCR


@dataclass(frozen=True)
class Quality:
    verdict: Verdict
    devanagari_letters: int
    anomalies: int  # orthographically impossible sequences + known mis-mapped words
    good_words: int  # correctly spelled high-frequency GR words

    @property
    def anomaly_rate(self) -> float:
        return self.anomalies / max(self.devanagari_letters, 1)


_DEV_LETTER = re.compile(r"[ऀ-ॣॲ-ॿ]")
_MATRA = "ािीुूृॄॅॆेैॉॊोौ"
# Impossible in well-formed Devanagari: a vowel sign repeated, or a vowel sign / anusvara
# starting a word.
_IMPOSSIBLE = re.compile(rf"([{_MATRA}])\1|(?:^|(?<=\s))[{_MATRA}ंः]", re.MULTILINE)
# Signature mis-mappings seen in the wild on GR PDFs (broken ToUnicode, न/ि and व/न swaps).
_KNOWN_BAD = re.compile(r"शासि|निर्गय|निभाग|नदिा|मांत्रालय|सांदभग|मागग|िगग")
_KNOWN_GOOD = re.compile(r"शासन|निर्णय|विभाग|दिनांक|मंत्रालय|संदर्भ|महाराष्ट्र")


def assess(text: str) -> Quality:
    """Judge whether a page's extracted text can be trusted."""
    letters = len(_DEV_LETTER.findall(text))
    latin = sum(ch.isascii() and ch.isalpha() for ch in text)
    anomalies = len(_IMPOSSIBLE.findall(text)) + 3 * len(_KNOWN_BAD.findall(text))
    good = len(_KNOWN_GOOD.findall(text))
    if letters < 20 and latin < 40:
        verdict = Verdict.EMPTY
    elif letters >= 20 and (anomalies / letters > 0.01 or (anomalies >= 3 and good == 0)):
        verdict = Verdict.CORRUPT
    else:
        verdict = Verdict.OK
    return Quality(verdict, letters, anomalies, good)


def extract(pdf_path: str | Path) -> list[Page]:
    """Read every page's text layer as lines with bounding boxes."""
    doc = pdfium.PdfDocument(str(pdf_path))
    pages: list[Page] = []
    try:
        for idx in range(len(doc)):
            pdf_page = doc[idx]
            width, height = pdf_page.get_size()
            tp = pdf_page.get_textpage()
            page = Page(number=idx + 1, width=width, height=height)
            buf: list[str] = []
            boxes: list[BBox] = []

            def flush() -> None:
                text = "".join(buf).strip()
                if text and boxes:
                    x0 = min(b[0] for b in boxes)
                    x1 = max(b[2] for b in boxes)
                    top = min(height - b[3] for b in boxes)
                    bottom = max(height - b[1] for b in boxes)
                    page.lines.append(Line(text, (x0, top, x1, bottom)))
                buf.clear()
                boxes.clear()

            for i in range(tp.count_chars()):
                ch = tp.get_text_range(i, 1)
                if ch in ("\r", "\n"):
                    flush()
                    continue
                buf.append(ch)
                left, bottom, right, top = tp.get_charbox(i)
                if right > left:  # generated spaces have empty boxes
                    boxes.append((left, bottom, right, top))
            flush()
            tp.close()
            pdf_page.close()
            pages.append(page)
    finally:
        doc.close()
    return pages
