"""Pluggable OCR engines. Every engine returns lines in PDF-point coordinates (top-left origin)
so OCR lines and text-layer lines can be compared and drawn on the same page."""

from __future__ import annotations

import csv
import io
import shutil
import subprocess
from dataclasses import dataclass
from typing import Protocol

import pypdfium2 as pdfium
from PIL import Image

from nirnay.textlayer import BBox

DPI = 300
SCALE = DPI / 72  # PDF points -> pixels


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
        self.name = f"tesseract:{langs}"

    def recognize(self, image: Image.Image) -> list[OcrLine]:
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        proc = subprocess.run(
            [self.binary, "stdin", "stdout", "-l", self.langs, "--psm", str(self.psm),
             "--dpi", str(DPI), "tsv"],
            input=buf.getvalue(),
            capture_output=True,
            check=True,
        )
        return _lines_from_tsv(proc.stdout.decode("utf-8"))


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
