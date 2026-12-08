# Nirnay (निर्णय)

**Maharashtra Government Resolutions, read into data you can check.**

A GR is a Marathi PDF whose text layer is usually broken: copy a line and you get garbled Devanagari. Nirnay reads the page itself, pulls out the facts, and keeps the page and box each one came from, so a person can check any value in a second.

**[Live demo](https://nirnay-demo-beta.vercel.app)** (read-only, 38 real GRs)

![Nirnay home page](docs/img/home.jpg)

> Independent open-source project. Not an official website and not affiliated with the Government of Maharashtra.

## What you get from one GR

Subject, department, document type, GR number, issue date, amounts and referenced resolutions. Each has its source text, page, box and confidence, and one of these states:

| State | Meaning |
|---|---|
| **Verified ×2** | The digits read by OCR also appear in the PDF's own text layer. The unit word (lakh, crore) is not checked. |
| **Auto** | Read with high confidence, no second source |
| **Needs review** | Low confidence, or a kind of value that a person should always confirm |
| **Accepted / Corrected / Rejected** | A person has decided. Re-reading the PDF keeps these decisions. |

![Review screen: the page on the left, the facts on the right](docs/img/review.jpg)

## Run it

Needs Docker.

```bash
git clone https://github.com/Aarya-Mhatre69/indic-normalize
cd indic-normalize
docker compose up --build
```

Open http://localhost:8000, then import a GR by its 18-digit code or upload a PDF. Export one GR or all of them as CSV or JSON. PDFs, the OCR cache and the SQLite database stay in `data/` on your machine.

There is **no login yet**, so the compose file listens on `127.0.0.1` only. Do not expose it to a network as it is.

![Workspace listing the GRs](docs/img/workspace.jpg)

## How it works

```
PDF ──► text layer check ──► OCR (Tesseract: mar + hin + eng) ──► extract ──► cross-check digits ──► review ──► CSV / JSON
```

- Pages with Devanagari are always OCR'd. The broken text layer is kept only as a second reading of the digits.
- A second Marathi-only pass fixes stray Latin words inside Marathi lines.
- Amounts are parsed by `indic-normalize` (below) as exact `Decimal` values, never `float`.
- Amounts inside tables take their unit from the table heading and are always sent to review.

| Part | Where | Built with |
|---|---|---|
| Text library | [`src/indic_normalize`](src/indic_normalize) | Python, no dependencies |
| Service | [`service/`](service) | FastAPI, SQLite, Tesseract 5 |
| Web app | [`web/`](web) | React, Vite |

## Pilot results

38 GRs from several departments:

- 153 facts verified against a second source, 186 auto, 72 sent to review.
- 107 amounts found in 24 GRs. 20 of them are table cells, all marked for review.
- GR number verified in 34 of the 36 GRs where one was read; issue date in 32 of 36.
- A few seconds per page on a laptop CPU.

**These are not accuracy figures.** "Verified" shows that two readings agree, and only a handful of facts have been checked by a person. Measuring real accuracy against hand-checked GRs is the next job.

## The library: indic-normalize

Zero-dependency toolkit for **mixed Hindi / Marathi / English** text: script detection, Indic-digit conversion, and exact parsing of Indian money amounts such as `₹1.5 crore`.

```python
from indic_normalize import find_amounts, normalize_numerals, script_spans, clean_for_nlp

text = "Maine ₹1.5 crore ka loan liya, EMI Rs. 2,50,000 hai। मुझे १.५ करोड़ चाहिए आणि २ कोटी पण. Call 2L now"
for a in find_amounts(text):
    print(a.text, a.value)
# ₹1.5 crore 15000000
# Rs. 2,50,000 250000
# १.५ करोड़ 15000000
# २ कोटी 20000000
# 2L 200000

normalize_numerals("मूल्य ₹१,२५,०००")      # 'मूल्य ₹1,25,000'
clean_for_nlp("  नमस्ते​   दुनिया  १२३ ")  # 'नमस्ते दुनिया 123'
[(s.script.value, s.text) for s in script_spans("hello नमस्ते 12")]
# [('LATIN', 'hello '), ('DEVANAGARI', 'नमस्ते 12')]
```

It is not on PyPI yet. Install from source:

```bash
pip install git+https://github.com/Aarya-Mhatre69/indic-normalize
```

| Function | Purpose |
|---|---|
| `detect_script(text)` | One `Script` (Latin, Devanagari, Bengali, ...), `MIXED`, or `NONE` |
| `script_spans(text)` | Contiguous script runs that tile the whole string |
| `normalize_numerals(text)` | Any Unicode decimal digit to ASCII, length-preserving |
| `parse_indian_amount(text)` | Whole string is one amount, else `ValueError` |
| `find_amounts(text)` | All amounts in running text, with offsets |
| `clean_for_nlp(text)` | NFC, zero-width removal (keeps conjunct joiners), nukta fold, digits, whitespace; idempotent |

Units: thousand/`k`/`हजार`, lakh/`L`/`लाख`, crore/`Cr`/`करोड़`/`कोटी`, arab/`अरब`/`अब्ज`. Currency: `₹`, `Rs.`, `INR`, `रु`, `रुपये`, `rupees`. Full contract: [docs/design.md](docs/design.md). Prior art: [docs/prior-art.md](docs/prior-art.md).

### Benchmark

Amount extraction on a labelled gold set ([benchmarks/](benchmarks/): 328 sentences, 287 amounts in English, Hinglish, Hindi and Marathi, with 63 hard negatives such as phone numbers, years and "5 kg").

| | Precision | Recall | F1 | Exact-text accuracy |
|---|---|---|---|---|
| Naive regex (ASCII digits, English units) | 0.947 | 0.812 | 0.874 | 0.832 |
| **indic-normalize** | **0.986** | **1.000** | **0.993** | **0.988** |

```bash
uv run python benchmarks/run_eval.py
```

The gold set is synthetic, written by an AI annotator that did not see the implementation, and has not been audited by a person. The baseline is one regex, not other libraries. All 4 false positives are negative amounts, which the gold set treats as out of scope: `-₹500` is now read as negative, while accounting-style `(Rs 1,200)` is still read as positive.

### Limits

No accounting-style `(…)` negatives, no spoken number words (`डेढ़ लाख`, `सव्वा`), no non-INR currencies, no Romanised unit spellings like `hazaar`, no Romanised-Hinglish spelling normalisation.

## Develop

```bash
uv sync
uv run pytest
uv run --package nirnay --with pytest pytest service/tests
```

```bash
cd web
npm install
npm run dev
```

The dev server expects the API on `localhost:8000`. The read-only demo is a static snapshot of a running instance: `uv run --package nirnay python scripts/build_demo.py`, then build `web/` with `VITE_DEMO=1`.

## License

MIT
