# indic-normalize design / API contract

Pure Python >= 3.10, **zero runtime dependencies**, stdlib `unicodedata`/`re`/`decimal` only. Fully typed (`py.typed`). Deterministic, no network.

## Public API (`indic_normalize/__init__.py` re-exports exactly these)

```python
class Script(str, Enum):
    LATIN, DEVANAGARI, BENGALI, GURMUKHI, GUJARATI, ODIA, TAMIL, TELUGU, KANNADA, MALAYALAM, OTHER, MIXED, NONE
    # NONE = no script-bearing letters (digits/punct/space only)

def detect_script(text: str) -> Script                   # see below
def script_spans(text: str) -> list[ScriptSpan]          # ScriptSpan(script, start, end, text); contiguous runs
def normalize_numerals(text: str) -> str                 # any Unicode Nd digit -> ASCII 0-9; nothing else changes
def parse_indian_amount(text: str) -> Amount             # whole string must be one amount, else ValueError
def find_amounts(text: str) -> list[Amount]              # all amounts in running text, in order, non-overlapping
def clean_for_nlp(text: str, *, keep_joiners: bool = True, fold_nukta: bool = True) -> str

@dataclass(frozen=True) class Amount: value: Decimal; currency: str  # "INR"; start: int; end: int; text: str
```

`detect_script` returns `Script.X` when exactly one script's letters are present, `"MIXED"` (a `Script`-typed member `Script.MIXED`) when two or more, `Script.NONE` when none. **Decision: `Script.MIXED` is an enum member.** Common/Inherited chars (digits, punctuation, spaces, combining marks of an Indic script, danda `। ॥`) never count as a letter of another script. Combining marks and viramas belong to the script of the preceding letter.

## normalize_numerals
Uses `unicodedata.decimal(ch)` for category Nd. Handles Devanagari, Bengali, Gurmukhi, Gujarati, Odia, Tamil, Telugu, Kannada, Malayalam, Arabic-Indic, fullwidth. Idempotent. Length-preserving (1 char -> 1 char).

## Amount grammar (parse_indian_amount / find_amounts)
```
amount   := [cur] ws? number ws? [unit] | number ws? [unit] ws? [cur-word]
cur      := ₹ | Rs | Rs. | INR | रु | रु. | रुपये/रुपए/रूपये/रुपया (prefix or suffix)
number   := digits (ASCII or any Indic Nd digits), optional Indian OR western grouping commas, optional .decimals
unit     := thousand | lakh | crore | arab | k
```
Unit aliases (case-insensitive for Latin; matched on word boundary):
- thousand ×10^3: `thousand`, `k`, `हजार`, `हज़ार`, `हजार` (Marathi same spelling)
- lakh ×10^5: `lakh`, `lakhs`, `lac`, `lacs`, `l` (only directly attached, e.g. `2L`), `लाख`, `लक्ष` (Marathi, common in GRs)
- crore ×10^7: `crore`, `crores`, `cr`, `cr.`, `करोड़`, `करोड`, `कोटी`
- arab ×10^9: `arab`, `arabs`, `अरब`, `अब्ज`

Rules:
- Value is exact `Decimal`; never `float`. `1.5 crore` -> `Decimal("15000000")`. Result must have no float artefacts.
- Grouping commas are stripped only if they form valid Indian (`1,50,000`) or western (`150,000`) grouping; otherwise it is not one amount (find_amounts yields the leading valid part only).
- A bare number with **no** currency marker and **no** unit is NOT an amount for `find_amounts` (avoid matching "page 12"); `parse_indian_amount("1,50,000")` IS accepted (whole-string call is explicit intent) with currency "INR".
- Single-letter `l`/`k` only count when glued to the digit (`2L`, `5k`), never when separated by space.
- Negative: only an explicit minus glued to the marker (`-₹500`, `₹-500`, `-Rs 1,200`). Parentheses are
  not read as negative: Indian orders use them to restate amounts (`(रु. 5 लाख)`).
- Ranges: `रु.56100-177500`, `5 ते 10 लाख`, `Rs 5 to 10 crore` give both ends, each borrowing the other's
  currency or unit. Only ascending pairs, so `2025-26` and dates are never ranges.
- Unit without number (`lakh`) is not an amount.
- Span offsets index into the original input string.

## clean_for_nlp (order)
1. `unicodedata.normalize("NFC")`.
2. Remove zero-width chars: U+200B, U+FEFF, U+2060 always; U+200C/U+200D (ZWNJ/ZWJ) removed only if `keep_joiners=False` or when not adjacent to an Indic letter/virama (they are meaningful inside conjuncts).
3. `fold_nukta`: decompose precomposed nukta letters U+0958-U+095F to base + U+093C.
4. `normalize_numerals`.
5. Map `।` stays; collapse all Unicode whitespace runs to a single space; strip ends.
6. Idempotent: `clean(clean(x)) == clean(x)`.

## Module layout
```
src/indic_normalize/
  __init__.py   re-exports
  scripts.py    Script, detect_script, script_spans
  numerals.py   normalize_numerals
  amounts.py    Amount, parse_indian_amount, find_amounts
  clean.py      clean_for_nlp
tests/          pytest + hypothesis
```

## Known limits (v0.1)
No accounting-style `(…)` negatives, no spoken number words ("डेढ़ लाख", "सव्वा"), no fractions words, no non-INR currencies, no Romanised-Hindi units (`lakh`/`crore` Latin spellings are covered; `hazaar` is not).

## Decisions made during implementation (v0.1)
- `Script` is `(str, Enum)` (not `StrEnum`) to keep the 3.10 floor. `OTHER` counts as a script, so Latin + Arabic is `MIXED`.
- `script_spans` tiles the whole string; non-letters attach to the preceding run (leading ones to the first run). No letters gives one `NONE` span; `""` gives `[]`.
- `clean_for_nlp` removes U+200B/FEFF/2060 first, then applies the joiner rule, then NFC, numerals, whitespace. This (not NFC-first) is what makes it idempotent. ZWJ/ZWNJ are kept if the nearest non-joiner neighbour on either side is an Indic letter or mark.
- `fold_nukta=True` is effectively NFC (U+0958-095F are composition exclusions); `False` protects them (and Bengali/Gurmukhi/Odia equivalents) from NFC.
- Amounts: integral results are returned as integer `Decimal`; surrounding whitespace is ignored by `parse_indian_amount`; `Rs`/`INR`/`rupee(s)`/`रुपया` are accepted as suffixes; an invalid grouping keeps only the leading valid part (`₹1,50,00` gives `₹1`).
