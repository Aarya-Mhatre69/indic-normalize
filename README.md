<div align="center">

# नि · Nirnay (निर्णय)

### Read every GR. Trace every rupee.

Maharashtra Government Resolutions, turned from Marathi PDFs into data you can check.

[![CI](https://github.com/Aarya-Mhatre69/indic-normalize/actions/workflows/ci.yml/badge.svg?branch=nirnay)](https://github.com/Aarya-Mhatre69/indic-normalize/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/license-MIT-c25605)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-6e2231)
![Marathi first](https://img.shields.io/badge/%E0%A4%AE%E0%A4%B0%E0%A4%BE%E0%A4%A0%E0%A5%80-first-2f6b16)

**[Try the live demo](https://nirnay-demo-beta.vercel.app)** &nbsp;·&nbsp; **[Watch with sound (20 s)](docs/video/nirnay.mp4)** &nbsp;·&nbsp; **[Run it yourself](#run-it)**

[![Nirnay in 20 seconds: a copied GR line pastes as gibberish; Nirnay reads the page, boxes each fact, checks the digits and exports CSV](docs/video/nirnay.gif)](docs/video/nirnay.mp4)

</div>

## Why this exists

Copy a line out of a Government Resolution and this is often what you paste:

| On the page | In your clipboard |
|---|---|
| शासन निर्णय | िािंन शनणणय |
| नगर विकास विभाग | नगर शिकािं शिभाग |

Search fails, spreadsheets fail, and the money inside stays locked in PDFs. Nirnay reads the page itself, pulls out the facts, and keeps the page and box each one came from, so a person can check any value in a second.

> Independent open-source project. Not an official website and not affiliated with the Government of Maharashtra. The live demo is a read-only snapshot of 38 public GRs.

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

| Home | Workspace |
|---|---|
| ![Nirnay home page](docs/img/home.jpg) | ![Workspace listing the GRs](docs/img/workspace.jpg) |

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

## Help wanted

- **Hand-check GRs.** Real accuracy is not measured yet; checked examples are the most useful thing you can add.
- **Broken pages.** Open an issue with the GR code when a fact is read wrongly.
- **Harder amounts.** Spoken forms such as `डेढ़ लाख` and `सव्वा` are not parsed yet.

If it is useful to you, a star helps others find it.

## License

MIT
