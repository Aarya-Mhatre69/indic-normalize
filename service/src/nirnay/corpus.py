"""Fetch a sample of Maharashtra GRs: official PDF + orgpedia/mahGRs reference Marathi text.

The reference text (``*.mr.txt``) is orgpedia's own OCR output (MIT licence), NOT human gold.
We use it as a weak reference to triage pages and sanity-check our extraction.

Usage: uv run python -m nirnay.corpus --per-dept 5 --out data/gr
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import httpx

GITHUB_TREE = "https://api.github.com/repos/orgpedia/mahGRs/git/trees/main:GRs/{dept}"
RAW_TXT = "https://raw.githubusercontent.com/orgpedia/mahGRs/main/GRs/{dept}/{gr_id}.pdf.mr.txt"
PDF_URL = "https://gr.maharashtra.gov.in/Site/Upload/Government%20Resolutions/English/{gr_id}.pdf"

# Departments whose GRs are dense with sanctions / amounts.
DEFAULT_DEPTS = [
    "Finance_Department",
    "Planning_Department",
    "Water_Resources_Department",
    "Rural_Development_Department",
    "Public_Works_Department",
    "Tribal_Development_Department",
    "Urban_Development_Department",
    "Agriculture,_Dairy_Development,_Animal_Husbandry_and_Fisheries_Department",
]


def list_gr_ids(client: httpx.Client, dept: str) -> list[str]:
    r = client.get(GITHUB_TREE.format(dept=dept))
    r.raise_for_status()
    ids = [
        e["path"].removesuffix(".pdf.mr.txt")
        for e in r.json()["tree"]
        if e["path"].endswith(".pdf.mr.txt")
    ]
    return sorted(ids, reverse=True)  # GR ids start with yyyymmddhhmmss -> newest first


def fetch(out: Path, per_dept: int, depts: list[str], stride: int) -> None:
    out.mkdir(parents=True, exist_ok=True)
    manifest_path = out / "manifest.jsonl"
    seen = set()
    if manifest_path.exists():
        seen = {json.loads(line)["gr_id"] for line in manifest_path.read_text("utf-8").splitlines()}
    with httpx.Client(timeout=60, follow_redirects=True) as client, manifest_path.open(
        "a", encoding="utf-8"
    ) as manifest:
        for dept in depts:
            # Spread the sample over time instead of taking only the newest week.
            ids = list_gr_ids(client, dept)[::stride][:per_dept]
            for gr_id in ids:
                if gr_id in seen:
                    continue
                pdf = client.get(PDF_URL.format(gr_id=gr_id))
                txt = client.get(RAW_TXT.format(dept=dept, gr_id=gr_id))
                if pdf.status_code != 200 or not pdf.content.startswith(b"%PDF"):
                    print(f"skip {gr_id}: pdf {pdf.status_code}")
                    continue
                (out / f"{gr_id}.pdf").write_bytes(pdf.content)
                if txt.status_code == 200:
                    (out / f"{gr_id}.ref.txt").write_text(txt.text, "utf-8")
                rec = {"gr_id": gr_id, "department": dept, "pdf_url": PDF_URL.format(gr_id=gr_id)}
                manifest.write(json.dumps(rec, ensure_ascii=False) + "\n")
                print(f"ok {dept[:20]:20} {gr_id} {len(pdf.content) // 1024} KB")
                time.sleep(0.5)  # be polite to the government server


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("data/gr"))
    ap.add_argument("--per-dept", type=int, default=5)
    ap.add_argument("--stride", type=int, default=97, help="take every Nth GR to spread over years")
    ap.add_argument("--dept", action="append", help="department folder name (repeatable)")
    args = ap.parse_args()
    fetch(args.out, args.per_dept, args.dept or DEFAULT_DEPTS, args.stride)


if __name__ == "__main__":
    main()
