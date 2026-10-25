# Prior art (Step 0, checked 2026-10-26)

Searched PyPI / web for Indic text normalisation, Indian amount parsing and Hinglish handling. Findings are from search snippets, not hands-on testing; re-verify before any "better than X" claim.

| Package | Covers | Gap relative to indic-normalize |
|---|---|---|
| `indic-nlp-library` (0.92, May 2023) | Devanagari char normalisation, script info | Heavy, last release 2023, no amount parsing, no mixed-text span handling |
| `hindi-normalize` | Spoken Hindi number words to digits (ASR output) | Devanagari-only, number words, not currency amounts |
| `money-parser` | Strips symbols from `₹1,50,087.99` | Does not understand lakh/crore words or Indic scripts |
| `wordtonum`, `yubiconvert`, `NumWord` | English number words, Indian system | No `₹1.5 crore` shorthand, no Hindi/Marathi units |
| `dhvani` | Romanised Hinglish phonetic normalisation | Different problem (spelling variants); out of scope here |
| `ai4bharat-transliteration`, `hindiwsd` | Transliteration | Not normalisation; model-based |

## Differentiator
Zero-dependency, deterministic toolkit for **mixed Hindi / Marathi / English finance text**:
1. per-span script detection,
2. numeral conversion across all Indic digit sets,
3. amount extraction for `₹1.5 crore`, `Rs. 2,50,000`, `2L`, `१.५ करोड़`, `५० हजार`, `२ कोटी` into exact `Decimal`,
4. one `clean_for_nlp` entry point safe for Indic scripts (does not break conjuncts).

## Explicit non-goals
Romanised Hinglish spelling normalisation (use dhvani), transliteration, translation, spoken number words.
