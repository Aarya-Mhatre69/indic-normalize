"""Run the pipeline over a folder of GR PDFs and report field coverage and status mix.

Coverage = share of documents where a field was found at all. It is NOT accuracy: accuracy
is only measured on human-reviewed fields (see /api/metrics).

Usage (inside the nirnay image):
    python -m nirnay.batch /data/gr --cache /data/cache --out /data/batch.jsonl
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from nirnay.extract import extract_gr
from nirnay.ocr import TesseractEngine
from nirnay.reading import read_pdf

CORE = ["subject", "department", "doc_kind", "gr_number", "date", "reference", "amount"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--cache", type=Path, default=Path("data/cache"))
    ap.add_argument("--out", type=Path, default=Path("data/batch.jsonl"))
    args = ap.parse_args()

    engine = TesseractEngine()
    pdfs = sorted(args.folder.glob("*.pdf"))
    found: Counter[str] = Counter()
    status: Counter[str] = Counter()
    per_field_status: dict[str, Counter[str]] = {}
    with args.out.open("w", encoding="utf-8") as out:
        for pdf in pdfs:
            pages = read_pdf(pdf, engine, args.cache)
            fields = extract_gr(pages, pdf.stem)
            for name in {f.name for f in fields}:
                found[name] += 1
            for f in fields:
                status[f.status] += 1
                per_field_status.setdefault(f.name, Counter())[f.status] += 1
            out.write(json.dumps({"gr_id": pdf.stem, "fields": [asdict(f) for f in fields]},
                                 ensure_ascii=False) + "\n")

    n = len(pdfs)
    print(f"documents: {n}")
    print("coverage (docs with field):")
    for name in CORE:
        print(f"  {name:11} {found[name]:3}/{n}  {dict(per_field_status.get(name, {}))}")
    total = sum(status.values())
    shares = (f"{k}={v} ({v / total:.0%})" for k, v in status.most_common())
    print(f"fields: {total}  " + "  ".join(shares))


if __name__ == "__main__":
    main()
