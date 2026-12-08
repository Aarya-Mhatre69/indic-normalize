# indic-normalize

Zero-dependency Python toolkit for cleaning **mixed Hindi / Marathi / English** text: script detection, Indic-digit conversion, and exact parsing of Indian money amounts like `₹1.5 crore`.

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

## Nirnay: the app built on it
Nirnay (निर्णय) reads Maharashtra Government Resolution PDFs, pulls out subject, department, GR number,
date, amounts and references, and keeps the page and box for each one. A person reviews what it is unsure of.

```bash
docker compose up --build
```
Then open http://localhost:8000. Data (PDFs, OCR cache, SQLite) lives in `data/`. There is no login, so the
compose file listens on this machine only.

- Import a GR by its 18-digit code, or upload a PDF.
- Export one GR or all of them as CSV or JSON.
- "Verified" means the digits agree with a second source. It does not check the unit word (lakh, crore).
- Amounts inside tables take their unit from the table heading and are always marked for review.

Independent open-source project, not affiliated with the Government of Maharashtra.

## Install
```bash
pip install indic-normalize   # not yet published; see Status
```

## API
| Function | Purpose |
|---|---|
| `detect_script(text)` | One `Script` (Latin, Devanagari, Bengali, ... ), `MIXED`, or `NONE` |
| `script_spans(text)` | Contiguous script runs that tile the whole string |
| `normalize_numerals(text)` | Any Unicode decimal digit to ASCII, length-preserving |
| `parse_indian_amount(text)` | Whole string is one amount, else `ValueError`; exact `Decimal` |
| `find_amounts(text)` | All amounts in running text, with offsets |
| `clean_for_nlp(text)` | NFC, zero-width removal (keeps conjunct joiners), nukta fold, digits, whitespace; idempotent |

Units understood: thousand/`k`/`हजार`, lakh/`L`/`लाख`, crore/`Cr`/`करोड़`/`कोटी`, arab/`अरब`/`अब्ज`. Currency: `₹`, `Rs.`, `INR`, `रु`, `रुपये`, `rupees`. Values are `Decimal`, never `float`.

Full contract and known limits: [docs/design.md](docs/design.md). Prior art: [docs/prior-art.md](docs/prior-art.md).

## Evaluation
Amount extraction on a hand-labelled gold set ([benchmarks/](benchmarks/), 328 sentences, 287 amounts in English, Hinglish, Hindi and Marathi, including 63 hard negatives such as phone numbers, years and "5 kg"). Reproduce with `uv run python benchmarks/run_eval.py`.

| | Precision | Recall | F1 | Exact-text accuracy |
|---|---|---|---|---|
| Naive regex (ASCII digits, English units) | 0.947 | 0.812 | 0.874 | 0.832 |
| **indic-normalize** | **0.986** | **1.000** | **0.993** | **0.988** |

The baseline's recall collapses on Devanagari digits (0.26) and Devanagari unit words (0.64 on unit-word cases). Both are the cases this package exists for.

**Known failure (found by this benchmark):** negative amounts are not supported, so `-₹500` and `(Rs 1,200)` are extracted as positive values. All 4 false positives come from this documented limit. Treat the sign as unreliable until v0.2.

**Caveats:** the gold set is synthetic, written by an AI annotator that did not see the implementation, and has not been human-audited yet. The baseline is one regex, not other libraries. Do not read this as production accuracy on real bank SMS data.

## Measured (Python 3.10, Windows, 100-char mixed sentence, single run of this machine)
- Tests: 190 passing (pytest + hypothesis).
- `find_amounts` ~51 us, `clean_for_nlp` ~37 us, `script_spans` ~60 us, `normalize_numerals` ~20 us per call.

## Limits (v0.1)
No accounting-style `(…)` negatives, no spoken number words (`डेढ़ लाख`, `सव्वा`), no non-INR currencies, no Romanised unit spellings like `hazaar`, no Romanised-Hinglish spelling normalisation (see `dhvani` for that).

## Status
Pre-release 0.1.0, not yet on PyPI.

License: MIT
