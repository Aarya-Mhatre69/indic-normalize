"""Pluggable OCR engines. Every engine returns lines in PDF-point coordinates (top-left origin)
so OCR lines and text-layer lines can be compared and drawn on the same page."""

from __future__ import annotations

import csv
import io
import re
import shutil
import subprocess
from dataclasses import dataclass
from typing import Protocol

import pypdfium2 as pdfium
from PIL import Image

from nirnay.textlayer import BBox

DPI = 300
SCALE = DPI / 72  # PDF points -> pixels
_DEVANAGARI = re.compile(r"[\u0900-\u097f]")
_STRAY = re.compile(r"[a-z]{3,}")  # lowercase only: keeps codes like PF or GR untouched
_PURE_DEVA = re.compile(r"[\u0900-\u097f\u200c\u200d]+")


@dataclass
class OcrLine:
    text: str
    bbox: BBox  # PDF points
    confidence: float  # 0..1, mean word confidence


class OcrEngine(Protocol):
    name: str

    def recognize(self, image: Image.Image) -> list[OcrLine]: ...


def render_page(pdf_path: str, page_number: int, dpi: int = DPI) -> Image.Image:
    doc = pdfium.PdfDocument(pdf_path)
    try:
        page = doc[page_number - 1]
        img = page.render(scale=dpi / 72).to_pil()
        page.close()
        return img
    finally:
        doc.close()


class TesseractEngine:
    """Tesseract 5 via its CLI (TSV output). Default: Marathi + Hindi + English."""

    def __init__(self, langs: str = "mar+hin+eng", psm: int = 3, binary: str = "tesseract"):
        if shutil.which(binary) is None:
            raise RuntimeError(f"{binary!r} not found; run inside the nirnay Docker image")
        self.binary = binary
        self.langs = langs
        self.psm = psm
        self.name = f"tesseract:{langs}+r1"  # bump when the output changes (cache key)

    def recognize(self, image: Image.Image) -> list[OcrLine]:
        lines = _lines_from_tsv(self._run(image, self.langs, self.psm, "tsv"))
        for ln in lines:
            if _DEVANAGARI.search(ln.text) and any(map(_STRAY.fullmatch, ln.text.split())):
                x0, y0, x1, y1 = (v * SCALE for v in ln.bbox)
                crop = image.crop((int(x0) - 12, int(y0) - 10, int(x1) + 12, int(y1) + 10))
                ln.text = merge_second_reading(ln.text, self._run(crop, "mar", 7))
        return lines

    def _run(self, image: Image.Image, langs: str, psm: int, *output: str) -> str:
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        proc = subprocess.run(
            [self.binary, "stdin", "stdout", "-l", langs, "--psm", str(psm),
             "--dpi", str(DPI), *output],
            input=buf.getvalue(),
            capture_output=True,
            check=True,
        )
        return proc.stdout.decode("utf-8")


def merge_second_reading(first: str, second: str) -> str:
    """Replace a stray Latin word only when the Marathi-only reading has a clean word there."""
    a, b = first.split(), second.split()
    if len(a) != len(b):
        return first
    return " ".join(
        y if _STRAY.fullmatch(x) and _PURE_DEVA.fullmatch(y) else x
        for x, y in zip(a, b, strict=False)
    )


def _lines_from_tsv(tsv: str) -> list[OcrLine]:
    """Group Tesseract word rows (level 5) into lines keyed by (block, par, line)."""
    groups: dict[tuple[str, str, str], list[dict[str, str]]] = {}
    for row in csv.DictReader(io.StringIO(tsv), delimiter="\t", quoting=csv.QUOTE_NONE):
        if row.get("level") != "5" or not (row.get("text") or "").strip():
            continue
        groups.setdefault((row["block_num"], row["par_num"], row["line_num"]), []).append(row)
    lines: list[OcrLine] = []
    for words in groups.values():
        x0 = min(int(w["left"]) for w in words)
        y0 = min(int(w["top"]) for w in words)
        x1 = max(int(w["left"]) + int(w["width"]) for w in words)
        y1 = max(int(w["top"]) + int(w["height"]) for w in words)
        confs = [float(w["conf"]) for w in words if float(w["conf"]) >= 0]
        lines.append(
            OcrLine(
                text=" ".join(w["text"] for w in words),
                bbox=(x0 / SCALE, y0 / SCALE, x1 / SCALE, y1 / SCALE),
                confidence=(sum(confs) / len(confs) / 100) if confs else 0.0,
            )
        )
    lines.sort(key=lambda ln: (round(ln.bbox[1] / 4), ln.bbox[0]))
    return lines
