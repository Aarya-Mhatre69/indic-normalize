"""Read a PDF into per-page lines: OCR for Devanagari pages, text layer kept as a second reading.

OCR results are cached on disk by (pdf sha256, page, engine) because OCR is the slow step
(~3 s/page on CPU) and re-processing after an extractor change should be instant.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from indic_normalize import normalize_numerals

from nirnay import textlayer
from nirnay.ocr import OcrEngine, OcrLine, render_page
from nirnay.textlayer import BBox, Verdict


@dataclass
class ReadLine:
    text: str
    bbox: BBox
    confidence: float
    source: str  # "ocr" | "text_layer"


@dataclass
class ReadPage:
    number: int
    width: float
    height: float
    verdict: str  # text-layer verdict
    lines: list[ReadLine] = field(default_factory=list)
    layer_digits: str = ""  # every digit run of the text layer, ASCII, commas removed

    def has_digits(self, digits: str) -> bool:
        return bool(digits) and f"|{digits}|" in self.layer_digits


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _digit_stream(text: str) -> str:
    """Digit runs joined by '|' so '25,00,000' and '2500000' match but runs never merge."""
    runs: list[str] = []
    cur: list[str] = []
    for ch in normalize_numerals(text):
        if ch.isdigit():
            cur.append(ch)
        elif ch in ",." and cur:  # keep decimals out; commas are grouping
            if ch == ".":
                runs.append("".join(cur))
                cur = []
        else:
            if cur:
                runs.append("".join(cur))
            cur = []
    if cur:
        runs.append("".join(cur))
    return "|" + "|".join(runs) + "|"


def read_pdf(pdf_path: Path, engine: OcrEngine | None, cache_dir: Path | None) -> list[ReadPage]:
    sha = sha256_file(pdf_path)
    pages: list[ReadPage] = []
    for tl_page in textlayer.extract(pdf_path):
        quality = textlayer.assess(tl_page.text)
        page = ReadPage(
            number=tl_page.number,
            width=tl_page.width,
            height=tl_page.height,
            verdict=quality.verdict.value,
            layer_digits=_digit_stream(tl_page.text),
        )
        needs_ocr = quality.verdict is not Verdict.OK or quality.devanagari_letters > 0
        if needs_ocr and engine is not None:
            ocr_lines = _ocr_cached(pdf_path, sha, tl_page.number, engine, cache_dir)
            page.lines = [ReadLine(ln.text, ln.bbox, ln.confidence, "ocr") for ln in ocr_lines]
        else:
            # Trustworthy text layer (e.g. English-only GR): exact text, full confidence.
            page.lines = [ReadLine(ln.text, ln.bbox, 1.0, "text_layer") for ln in tl_page.lines]
        pages.append(page)
    return pages


def _ocr_cached(
    pdf_path: Path, sha: str, page_no: int, engine: OcrEngine, cache_dir: Path | None
) -> list[OcrLine]:
    cache_file = None
    if cache_dir is not None:
        safe_engine = engine.name.replace(":", "_").replace("+", "-")
        cache_file = cache_dir / sha[:16] / f"p{page_no:03d}.{safe_engine}.json"
        if cache_file.exists():
            raw = json.loads(cache_file.read_text("utf-8"))
            return [OcrLine(r["text"], tuple(r["bbox"]), r["confidence"]) for r in raw]  # type: ignore[arg-type]
    lines = engine.recognize(render_page(str(pdf_path), page_no))
    if cache_file is not None:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(
            json.dumps([asdict(ln) for ln in lines], ensure_ascii=False), "utf-8"
        )
    return lines
