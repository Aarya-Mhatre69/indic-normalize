"""Snapshot a running Nirnay into static files for the read-only hosted demo.

    uv run --package nirnay python scripts/build_demo.py          # API on localhost:8000
    cd web && VITE_DEMO=1 npm run build                           # then host web/dist

The output (web/public/demo) is generated data and is not committed.
"""

from __future__ import annotations

import io
import json
import shutil
import sys
from pathlib import Path

import httpx
from PIL import Image

OUT = Path(__file__).resolve().parents[1] / "web" / "public" / "demo"


def main(base: str = "http://localhost:8000") -> None:
    shutil.rmtree(OUT, ignore_errors=True)
    for sub in ("docs", "pages", "export"):
        (OUT / sub).mkdir(parents=True)
    with httpx.Client(base_url=base, timeout=120) as api:

        def fetch(path: str) -> bytes:
            return api.get(path).raise_for_status().content

        docs = [d for d in json.loads(fetch("/api/documents")) if d["status"] == "done"]
        (OUT / "documents.json").write_text(json.dumps(docs, ensure_ascii=False), "utf-8")
        (OUT / "metrics.json").write_bytes(fetch("/api/metrics"))
        for fmt in ("csv", "json"):
            (OUT / "export" / f"all.{fmt}").write_bytes(fetch(f"/api/export.{fmt}"))
        for d in docs:
            doc_id = d["id"]
            raw = fetch(f"/api/documents/{doc_id}")
            (OUT / "docs" / f"{doc_id}.json").write_bytes(raw)
            for fmt in ("csv", "json"):
                body = fetch(f"/api/documents/{doc_id}/export.{fmt}")
                (OUT / "export" / f"{doc_id}.{fmt}").write_bytes(body)
            for page in json.loads(raw)["result"]["pages"]:
                n = page["number"]
                png = Image.open(io.BytesIO(fetch(f"/api/documents/{doc_id}/pages/{n}.png")))
                png.convert("L").save(OUT / "pages" / f"{doc_id}-{n}.webp", quality=72, method=6)
    size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
    print(f"{len(docs)} GRs, {size / 1e6:.1f} MB in {OUT}")


if __name__ == "__main__":
    main(*sys.argv[1:])
