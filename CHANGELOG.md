# Changelog

## Unreleased

- Add: both ends of money ranges (`रु.56100-177500`, `5 ते 10 लाख`).
- Add: explicit negatives (`-₹500`, `₹-500`).
- Marathi `लक्ष` recognised as lakh (was silently parsed as a bare number: `रु. 150 लक्ष` gave 150).
- `रुपये`/`रुपए`/`रूपये`/`रुपया` accepted before the number (`रुपये २५,००,०००/-`).
- Marathi case endings after units (`3000 कोटीची`, `5 लाखांच्या`) no longer drop the unit (was ₹3000 for ₹3000 crore).
- Indian grouping may start with 3 digits (`102,15,81,000` = ₹102.16 crore; was ₹102).
- All found on real Maharashtra GRs while building Nirnay (`service/`).

## 0.1.0 - 2026-11-04
Initial release: `detect_script`, `script_spans`, `normalize_numerals`, `parse_indian_amount`, `find_amounts`, `clean_for_nlp`.
