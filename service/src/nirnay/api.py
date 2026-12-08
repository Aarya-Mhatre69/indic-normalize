"""Nirnay HTTP API.

POST /api/documents            upload a PDF (multipart "file")
POST /api/documents/import     {"gr_id": "..."}: fetch from the official GR portal
GET  /api/documents            list with per-document summary
GET  /api/documents/{id}       full result: pages (lines + boxes) and fields
GET  /api/documents/{id}/pages/{n}.png   rendered page for the viewer
POST /api/documents/{id}/fields/{field_id}  {"action": accept|correct|reject, "value": ...}
GET  /api/metrics              review-queue and correction stats for the deployment
GET  /api/export.{csv|json}    every fact from every processed GR
GET  /api/documents/{id}/export.{csv|json}   facts of one GR
"""

from __future__ import annotations

import csv
import io
import json
import os
import re
import uuid
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path
from typing import Any

import httpx
from fastapi import BackgroundTasks, FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from nirnay.corpus import PDF_URL
from nirnay.extract import extract_gr
from nirnay.ocr import OcrEngine, TesseractEngine, render_page
from nirnay.reading import read_pdf, sha256_file
from nirnay.store import Store, summarize

DATA = Path(os.environ.get("NIRNAY_DATA", "data"))
PDF_DIR = DATA / "pdfs"
CACHE_DIR = DATA / "cache"
GR_ID = re.compile(r"\d{18}")

app = FastAPI(title="Nirnay", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("NIRNAY_CORS", "http://localhost:5173").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)
store = Store(DATA / "nirnay.sqlite3")


@lru_cache(maxsize=1)
def engine() -> OcrEngine | None:
    try:
        return TesseractEngine()
    except RuntimeError:
        return None  # text-layer only (dev on a machine without Tesseract)


def _apply(f: dict[str, Any], action: str, value: str | None) -> None:
    if action == "correct":
        f["value"], f["source"], f["status"] = value, "human", "corrected"
    elif action == "accept":
        f["status"] = "verified" if f["status"] == "verified" else "accepted"
    else:
        f["status"] = "rejected"


def _replay_reviews(doc_id: str, fields: list[dict[str, Any]]) -> None:
    """Re-reading a document must never lose what a person already decided."""
    for c in store.corrections(doc_id):
        match = next((f for f in fields
                      if f["name"] == c["field_name"] and f["value"] == c["old_value"]), None)
        if match is not None:
            _apply(match, c["action"], c["new_value"])


def process(doc_id: str) -> None:
    doc = store.get(doc_id)
    if doc is None:
        return
    store.set_status(doc_id, "processing")
    try:
        eng = engine()
        pages = read_pdf(PDF_DIR / f"{doc_id}.pdf", eng, CACHE_DIR)
        fields = extract_gr(pages, doc["gr_id"])
        records = [asdict(f) for f in fields]
        _replay_reviews(doc_id, records)
        result = {"pages": [asdict(p) for p in pages], "fields": records}
        store.save_result(doc_id, eng.name if eng else "text_layer_only", result)
    except Exception as exc:  # surfaced to the UI, not swallowed
        store.set_status(doc_id, "failed", f"{type(exc).__name__}: {exc}")


def _ingest(pdf: bytes, filename: str, tasks: BackgroundTasks) -> dict[str, Any]:
    if not pdf.startswith(b"%PDF"):
        raise HTTPException(415, "only PDF files are supported")
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    tmp = PDF_DIR / f"upload-{uuid.uuid4().hex}.tmp"
    tmp.write_bytes(pdf)
    doc_id = sha256_file(tmp)[:16]
    tmp.replace(PDF_DIR / f"{doc_id}.pdf")
    m = GR_ID.search(filename)
    store.upsert_document(doc_id, filename, m.group() if m else None)
    tasks.add_task(process, doc_id)
    return {"id": doc_id, "status": "queued"}


@app.post("/api/documents", status_code=202)
async def upload(file: UploadFile, tasks: BackgroundTasks) -> dict[str, Any]:
    return _ingest(await file.read(), file.filename or "upload.pdf", tasks)


class ImportReq(BaseModel):
    gr_id: str


@app.post("/api/documents/import", status_code=202)
def import_gr(req: ImportReq, tasks: BackgroundTasks) -> dict[str, Any]:
    if not GR_ID.fullmatch(req.gr_id):
        raise HTTPException(422, "gr_id must be the 18-digit GR code")
    r = httpx.get(PDF_URL.format(gr_id=req.gr_id), timeout=60, follow_redirects=True)
    if r.status_code != 200:
        raise HTTPException(502, f"GR portal returned {r.status_code}")
    return _ingest(r.content, f"{req.gr_id}.pdf", tasks)


@app.get("/api/documents")
def list_documents() -> list[dict[str, Any]]:
    return store.list()


@app.get("/api/documents/{doc_id}")
def get_document(doc_id: str) -> dict[str, Any]:
    doc = store.get(doc_id)
    if doc is None:
        raise HTTPException(404, "no such document")
    return doc


@app.get("/api/documents/{doc_id}/pages/{n}.png")
def page_image(doc_id: str, n: int) -> Response:
    pdf = PDF_DIR / f"{doc_id}.pdf"
    if not pdf.exists():
        raise HTTPException(404, "no such document")
    buf = io.BytesIO()
    render_page(str(pdf), n, dpi=110).save(buf, format="PNG")
    return Response(buf.getvalue(), media_type="image/png",
                    headers={"Cache-Control": "max-age=86400"})


class Review(BaseModel):
    action: str  # accept | correct | reject
    value: str | None = None


@app.post("/api/documents/{doc_id}/fields/{field_id}")
def review_field(doc_id: str, field_id: str, body: Review) -> dict[str, Any]:
    if body.action not in {"accept", "correct", "reject"}:
        raise HTTPException(422, "action must be accept, correct or reject")
    doc = store.get(doc_id)
    if doc is None or doc["result"] is None:
        raise HTTPException(404, "no such processed document")
    fields = doc["result"]["fields"]
    f = next((x for x in fields if x["id"] == field_id), None)
    if f is None:
        raise HTTPException(404, "no such field")
    old = f["value"]
    if body.action == "correct" and body.value is None:
        raise HTTPException(422, "value required for correct")
    _apply(f, body.action, body.value)
    store.record_correction(doc_id, field_id, f["name"], body.action, old, f["value"])
    store.save_result(doc_id, doc["engine"], doc["result"])
    return f


@app.get("/api/metrics")
def metrics() -> dict[str, Any]:
    docs = [d for d in store.list() if d["status"] == "done"]
    by_status: dict[str, int] = {}
    for d in docs:
        for k, v in d["summary"]["by_status"].items():
            by_status[k] = by_status.get(k, 0) + v
    corr = store.corrections()
    reviewed = [c for c in corr if c["action"] in {"accept", "correct"}]
    per_field: dict[str, dict[str, int]] = {}
    for c in reviewed:
        s = per_field.setdefault(c["field_name"], {"accepted": 0, "corrected": 0})
        s["accepted" if c["action"] == "accept" else "corrected"] += 1
    return {
        "documents": len(docs),
        "fields_by_status": by_status,
        "reviews": len(corr),
        # Field accuracy measured on human-reviewed fields only: the honest number.
        "reviewed_accuracy": (
            sum(1 for c in reviewed if c["action"] == "accept") / len(reviewed)
            if reviewed else None
        ),
        "per_field": per_field,
    }


COLUMNS = ["gr_id", "document_id", "field", "value", "raw_text", "page",
           "x0", "y0", "x1", "y1", "status", "confidence", "source", "checks"]


def _rows(doc: dict[str, Any]) -> list[dict[str, Any]]:
    """One row per fact. Facts a person rejected are left out."""
    return [
        {
            "gr_id": doc["gr_id"], "document_id": doc["id"], "field": f["name"],
            "value": f["value"], "raw_text": f["raw"], "page": f["page"],
            **dict(zip(("x0", "y0", "x1", "y1"), (round(v, 1) for v in f["bbox"]), strict=False)),
            "status": f["status"], "confidence": f["confidence"], "source": f["source"],
            "checks": "; ".join(f["checks"]),
        }
        for f in doc["result"]["fields"] if f["status"] != "rejected"
    ]


def _cell(v: Any) -> Any:
    """Stop spreadsheet apps from running text that starts like a formula."""
    if isinstance(v, str) and v[:1] in "=+-@\t\r" and not re.fullmatch(r"-?\d+(\.\d+)?", v):
        return "'" + v
    return v


def _export(rows: list[dict[str, Any]], fmt: str, name: str) -> Response:
    if fmt == "json":
        body = json.dumps(rows, ensure_ascii=False, indent=2).encode()
        media = "application/json"
    elif fmt == "csv":
        buf = io.StringIO()
        w = csv.DictWriter(buf, COLUMNS)
        w.writeheader()
        w.writerows({k: _cell(v) for k, v in r.items()} for r in rows)
        body = buf.getvalue().encode("utf-8-sig")  # BOM: Excel then shows Marathi correctly
        media = "text/csv; charset=utf-8"
    else:
        raise HTTPException(404, "export format must be csv or json")
    return Response(body, media_type=media,
                    headers={"Content-Disposition": f'attachment; filename="{name}.{fmt}"'})


@app.get("/api/export.{fmt}")
def export_all(fmt: str) -> Response:
    rows: list[dict[str, Any]] = []
    for d in store.list():
        if d["status"] == "done" and (doc := store.get(d["id"])) is not None:
            rows += _rows(doc)
    return _export(rows, fmt, "nirnay-facts")


@app.get("/api/documents/{doc_id}/export.{fmt}")
def export_one(doc_id: str, fmt: str) -> Response:
    doc = store.get(doc_id)
    if doc is None or doc["result"] is None:
        raise HTTPException(404, "no such processed document")
    return _export(_rows(doc), fmt, f"nirnay-{doc['gr_id'] or doc_id}")


# The built web app, when present (Docker image). Mounted last so /api wins.
_web = Path(os.environ.get("NIRNAY_WEB", "web-dist"))
if _web.is_dir():
    app.mount("/", StaticFiles(directory=_web, html=True), name="web")


__all__ = ["app", "summarize"]
