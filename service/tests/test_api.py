import importlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

SAMPLE = Path(__file__).resolve().parents[2] / "data" / "gr" / "202610011147080405.pdf"


class FakeOcr:
    """Stands in for Tesseract: returns fixed, correct Marathi lines for any page."""

    name = "fake"

    def recognize(self, image):
        from nirnay.ocr import OcrLine

        lines = ["विषय", "महाराष्ट्र शासन", "वित्त विभाग,",
                 "शासन निर्णय क्र. विविआ- २०२६ /प्र.क्र.२६२", "दिनांक : ०१.१०. २०२६"]
        return [OcrLine(t, (10, 20 * i, 300, 20 * i + 15), 0.95) for i, t in enumerate(lines)]


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("NIRNAY_DATA", str(tmp_path))
    import nirnay.api as api

    api = importlib.reload(api)
    api.engine.cache_clear()
    monkeypatch.setattr(api, "engine", lambda: FakeOcr())  # no Tesseract on the host
    return TestClient(api.app)


def test_rejects_non_pdf(client):
    r = client.post("/api/documents", files={"file": ("x.pdf", b"hello", "application/pdf")})
    assert r.status_code == 415


@pytest.mark.skipif(not SAMPLE.exists(), reason="sample corpus not downloaded")
def test_upload_process_review_metrics(client):
    r = client.post(
        "/api/documents", files={"file": (SAMPLE.name, SAMPLE.read_bytes(), "application/pdf")}
    )
    assert r.status_code == 202
    doc_id = r.json()["id"]

    doc = client.get(f"/api/documents/{doc_id}").json()
    assert doc["status"] == "done", doc.get("error")
    assert doc["gr_id"] == "202610011147080405"
    assert len(doc["result"]["pages"]) == 2
    fields = doc["result"]["fields"]
    names = {f["name"] for f in fields}
    assert {"department", "gr_number", "date"} <= names
    assert doc["engine"] == "fake"

    png = client.get(f"/api/documents/{doc_id}/pages/1.png")
    assert png.status_code == 200 and png.content[:4] == b"\x89PNG"

    f = fields[0]
    r = client.post(f"/api/documents/{doc_id}/fields/{f['id']}",
                    json={"action": "correct", "value": "fixed"})
    assert r.json()["status"] == "corrected" and r.json()["source"] == "human"
    m = client.get("/api/metrics").json()
    assert m["documents"] == 1 and m["reviews"] == 1 and m["reviewed_accuracy"] == 0.0

    assert client.get("/api/documents").json()[0]["summary"]["fields"] == len(fields)

    one = client.get(f"/api/documents/{doc_id}/export.csv")
    assert one.status_code == 200 and one.content.startswith(b"\xef\xbb\xbf")
    assert "attachment" in one.headers["content-disposition"]
    rows = client.get("/api/export.json").json()
    assert len(rows) == len(fields) and rows[0]["value"] == "fixed"
    assert client.get("/api/export.xml").status_code == 404

    # Reading the same PDF again keeps the human correction.
    client.post("/api/documents",
                files={"file": (SAMPLE.name, SAMPLE.read_bytes(), "application/pdf")})
    again = client.get(f"/api/documents/{doc_id}").json()["result"]["fields"]
    assert again[0]["value"] == "fixed" and again[0]["status"] == "corrected"


def test_csv_cells_cannot_start_a_formula():
    from nirnay.api import _cell

    assert _cell("=1+1") == "'=1+1" and _cell("-500") == "-500" and _cell("विभाग") == "विभाग"
