"""Extract structured fields from a Maharashtra GR, each with provenance and a review status.

Status rules (deliberately simple and explainable to a non-ML user):
- ``verified``: an independent second source agrees (text-layer digits, or the GR id's date).
- ``auto``: single source, OCR line confidence >= AUTO_CONF.
- ``review``: anything else. A human looks at it in the UI.
"""

from __future__ import annotations

import contextlib
import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from indic_normalize import clean_for_nlp, find_amounts, normalize_numerals
from nirnay.reading import ReadLine, ReadPage
from nirnay.textlayer import BBox

AUTO_CONF = 0.90


@dataclass
class Field:
    id: str
    name: str  # gr_number | doc_kind | date | department | subject | reference | amount
    value: str
    raw: str
    page: int
    bbox: BBox
    confidence: float
    source: str  # ocr | text_layer | human
    status: str  # verified | auto | review | corrected
    checks: list[str] = field(default_factory=list)
    context: str = ""


def _status(conf: float, verified: bool) -> str:
    if verified:
        return "verified"
    return "auto" if conf >= AUTO_CONF else "review"


def _norm(text: str) -> str:
    return clean_for_nlp(text)


_KIND = r"(?P<kind>निर्णय|आदेश|परिपत्रक|पूरकपत्र|शुद्धिपत्रक|अधिसूचना)"
_GR_NO = re.compile(rf"शासन\s*{_KIND}\s*(?:क्र(?:मांक)?|क्रं)\s*[.:]?\s*(?P<no>\S.*)")
_DATE = re.compile(r"(?P<d>\d{1,2})\s*[./-]\s*(?P<m>\d{1,2})\s*[./-]\s*(?P<y>(?:19|20)\d{2})")
_DATE_LABEL = re.compile(r"दि(?:नांक|\.)")
_MAH = re.compile(r"महाराष्ट्र\s*शासन")
_REF_START = re.compile(r"^\s*(?:संदर्भ|वाचा)")
_REF_END = re.compile(r"^\s*(?:प्रस्तावना|शासन\s*निर्णय\s*$|शासन\s*निर्णय\s*:|शासन\s*आदेश\s*$)")


# Month-name stems (Marathi, Hindi, and OCR variants such as जुले for जुलै), checked as prefixes.
_MONTHS = [
    (1, ("जाने",)), (2, ("फेब्रु", "फेबृ", "फरव")), (3, ("मार्च",)), (4, ("एप्रि", "अप्रै", "अप्रि")),
    (5, ("मे", "मई")), (6, ("जून",)), (7, ("जुलै", "जुले", "जुलाई")),
    (8, ("ऑग", "आॅग", "आग", "अग")), (9, ("सप्टे", "सप्टें", "सितं", "सित")),
    (10, ("ऑक्टो", "आक्टो", "अक्टू", "आॅक्टो")), (11, ("नोव्हे", "नोव्हें", "नवं")),
    (12, ("डिसें", "डिसे", "दिसं")),
]
_DATE_WORDS = re.compile(r"(?P<d>\d{1,2})\s*(?P<mon>[ऀ-ॿ]+)\s*,?\s*(?P<y>(?:19|20)\d{2})")


def _month(word: str) -> int | None:
    for num, stems in _MONTHS:
        for stem in stems:
            if word.startswith(stem) and (stem not in ("मे", "मई") or word == stem):
                return num
    return None


def _parse_date(text: str) -> date | None:
    """First date in ``text``: ``01.10.2026`` / ``17/11/2020`` or ``२८ एप्रिल, २०२५``."""
    t = normalize_numerals(text)
    found: list[tuple[int, date]] = []
    for m in _DATE.finditer(t):
        with contextlib.suppress(ValueError):
            found.append((m.start(), date(int(m["y"]), int(m["m"]), int(m["d"]))))
    for m in _DATE_WORDS.finditer(t):
        mon = _month(m["mon"])
        if mon is None:
            continue
        with contextlib.suppress(ValueError):
            found.append((m.start(), date(int(m["y"]), mon, int(m["d"]))))
    return min(found)[1] if found else None


def _gr_id_date(gr_id: str | None) -> date | None:
    if not gr_id or not re.fullmatch(r"\d{18}", gr_id):
        return None
    try:
        return date(int(gr_id[:4]), int(gr_id[4:6]), int(gr_id[6:8]))
    except ValueError:
        return None


def _page_stream(lines: list[ReadLine]) -> tuple[str, list[tuple[int, int, ReadLine]]]:
    parts: list[str] = []
    spans: list[tuple[int, int, ReadLine]] = []
    pos = 0
    for ln in lines:
        t = _norm(ln.text)
        spans.append((pos, pos + len(t), ln))
        parts.append(t)
        pos += len(t) + 1
    return " ".join(parts), spans


def _union(lines: list[ReadLine]) -> BBox:
    return (
        min(ln.bbox[0] for ln in lines),
        min(ln.bbox[1] for ln in lines),
        max(ln.bbox[2] for ln in lines),
        max(ln.bbox[3] for ln in lines),
    )


# A table heading such as "(रु. लाखात)" gives the unit for the bare numbers in the cells below.
_TABLE_UNIT = re.compile(r"(?P<unit>हजारात|लाखात|लक्षात|कोटीत)\s*\)")
_TABLE_MULT = {"हजारात": 10**3, "लाखात": 10**5, "लक्षात": 10**5, "कोटीत": 10**7}
_TABLE_END = re.compile(r"उपरोक्त|संकेतस्थळ|वरीलप्रमाणे|सदर\s+खर्च")
_CELL = re.compile(r"(?<![\d.,/-])(?:\d{1,3}(?:,\d{2,3})+|\d+)\.(?:\d{4}|\d{2})(?![\d.,/])")
_TABLE_LINES = 40
_STRAY_LATIN = re.compile(r"\b[a-z]{3,}\b")


def _table_cells(page: ReadPage) -> list[tuple[str, Decimal, ReadLine, str]]:
    """(raw cell, rupees, line, unit word) for decimal numbers under a unit heading."""
    out: list[tuple[str, Decimal, ReadLine, str]] = []
    unit, left = "", 0
    for ln in page.lines:
        text = _norm(ln.text)
        if m := _TABLE_UNIT.search(text):
            unit, left = m["unit"], _TABLE_LINES
            continue
        if not left:
            continue
        if _TABLE_END.search(text):
            left = 0
            continue
        left -= 1
        covered = [(a.start, a.end) for a in find_amounts(text)]
        for c in _CELL.finditer(normalize_numerals(text)):
            if any(s < c.end() and c.start() < e for s, e in covered):
                continue
            value = Decimal(c.group().replace(",", "")) * _TABLE_MULT[unit]
            if value:
                out.append((c.group(), value.quantize(Decimal(1)), ln, unit))
    return out


def extract_gr(pages: list[ReadPage], gr_id: str | None = None) -> list[Field]:
    fields: list[Field] = []
    if not pages or not pages[0].lines:
        return fields
    p1 = pages[0]
    lines = p1.lines
    texts = [_norm(ln.text) for ln in lines]

    def add(name: str, value: str, ln: list[ReadLine], verified: bool, checks: list[str],
            page: int = 1, context: str = "") -> None:
        conf = min(x.confidence for x in ln)
        fields.append(Field(
            id=f"{name}-{len(fields)}", name=name, value=value,
            raw=" ".join(x.text for x in ln), page=page, bbox=_union(ln),
            confidence=round(conf, 3), source=ln[0].source,
            status=_status(conf, verified), checks=checks, context=context,
        ))

    # Anchor lines on page 1.
    mah = next((i for i, t in enumerate(texts) if _MAH.search(t)), None)
    gr_line = next((i for i, t in enumerate(texts) if _GR_NO.search(t)), None)
    ref_start = next((i for i, t in enumerate(texts) if _REF_START.search(t)), None)

    # Subject: everything above "महाराष्ट्र शासन" (minus a leading "विषय:").
    if mah:
        subj_lines = lines[:mah]
        subj = " ".join(texts[:mah])
        subj = re.sub(r"^\s*विषय\s*[:-]?\s*", "", subj).strip()
        if subj:
            add("subject", subj, subj_lines, False, [])
            if _STRAY_LATIN.search(subj):
                fields[-1].status = "review"
                fields[-1].checks.append("Latin letters inside Marathi: check spelling")

    # Department: between "महाराष्ट्र शासन" and the GR-number line, ending in विभाग.
    if mah is not None:
        stop = gr_line if gr_line is not None and gr_line > mah else min(mah + 4, len(texts))
        for i in range(mah + 1, stop):
            if "विभाग" in texts[i]:
                dept = texts[i].strip(" ,.")
                add("department", dept, [lines[i]], False, [])
                break

    # GR number + kind.
    if gr_line is not None:
        m = _GR_NO.search(texts[gr_line])
        assert m is not None
        no = m["no"].strip().lstrip("ः:.-–— ").strip()
        digits = re.sub(r"\D", "", normalize_numerals(no))
        # Year and file numbers inside the GR number survive in the text layer: cross-check them.
        runs = re.findall(r"\d{3,}", normalize_numerals(no))
        ok = bool(runs) and all(p1.has_digits(r) for r in runs)
        checks = ["digits match text layer"] if ok else []
        add("doc_kind", m["kind"], [lines[gr_line]], False, [])
        add("gr_number", no, [lines[gr_line]], ok and bool(digits), checks)

    # Issue date: first dated "दिनांक" line before the references block.
    begin = gr_line if gr_line is not None else (mah or 0)
    end = ref_start if ref_start is not None and ref_start > begin else len(texts)
    expected = _gr_id_date(gr_id)
    for i in range(begin, min(end, begin + 8)):
        if _DATE_LABEL.search(texts[i]) and (d := _parse_date(texts[i])):
            checks = []
            if expected is not None and abs((expected - d).days) <= 7:
                checks.append(f"within 7 days of GR id date {expected.isoformat()}")
            add("date", d.isoformat(), [lines[i]], bool(checks), checks)
            break

    # References: each dated line in the संदर्भ block.
    if ref_start is not None:
        for i in range(ref_start, min(ref_start + 25, len(texts))):
            if i > ref_start and _REF_END.search(texts[i]):
                break
            if d := _parse_date(texts[i]):
                add("reference", d.isoformat(), [lines[i]], False, [], context=texts[i])
            elif _DATE_LABEL.search(texts[i]) and i + 1 < len(texts):
                # Date wrapped onto the next line: "दिनांक २१ डिसेंबर," / "२०१७."
                joined = f"{texts[i]} {texts[i + 1]}"
                if (d := _parse_date(joined)) and not _parse_date(texts[i + 1]):
                    add("reference", d.isoformat(), [lines[i], lines[i + 1]], False,
                        ["joined across a line break"], context=joined)

    # Amounts on every page. Lines are joined with spaces into one stream so an amount whose
    # unit wrapped to the next line ("रु.102.1581" / "कोटी") is read whole.
    for page in pages:
        stream, spans = _page_stream(page.lines)
        for a in find_amounts(stream):
            touched = [ln for (s0, s1, ln) in spans if s0 < a.end and a.start < s1]
            if not touched:
                continue
            num = re.search(r"\d[\d,]*", normalize_numerals(a.text))
            num_digits = num.group().replace(",", "") if num else ""
            ok = page.has_digits(num_digits)
            conf = min(ln.confidence for ln in touched)
            checks = ["digits match text layer"] if ok else []
            if len(touched) > 1:
                checks.append("joined across a line break")
            first = next(i for i, (s0, s1, _) in enumerate(spans) if s0 < a.end and a.start < s1)
            around = spans[max(first - 1, 0): first + len(touched) + 1]
            ctx = " ".join(_norm(sp[2].text) for sp in around)
            fields.append(Field(
                id=f"amount-{len(fields)}", name="amount", value=str(a.value),
                raw=a.text, page=page.number, bbox=_union(touched),
                confidence=round(conf, 3), source=touched[0].source,
                status=_status(conf, ok), checks=checks, context=ctx,
            ))
        # Table cells are read from a heading, not from the number itself: always for a person.
        for raw, value, ln, unit in _table_cells(page):
            fields.append(Field(
                id=f"amount-{len(fields)}", name="amount", value=str(value),
                raw=raw, page=page.number, bbox=ln.bbox,
                confidence=round(ln.confidence, 3), source=ln.source, status="review",
                checks=[f"table cell, unit from heading ({unit})"], context=_norm(ln.text),
            ))
    return fields
