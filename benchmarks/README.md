# gold_amounts.jsonl: annotation guidelines

1. One JSON object per line (UTF-8): `id`, `text`, `category`, `amounts[{surface, value}]`. All sentences are invented.
2. An amount is a monetary quantity expressed with a currency marker (₹, Rs, Rs., INR, रु, रु., रुपये) and/or a scale unit (thousand, lakh, crore, arab, k, L, Cr, हजार, लाख, करोड़, कोटी, अब्ज, अरब).
3. A bare number with no currency and no unit (page 12, OTP, year, phone, "800") is NOT an amount.
4. `surface` is the full span a human would mark, appearing verbatim in `text`: currency symbol + number + unit, e.g. `₹1.5 crore`, `Rs. 1,299`.
5. A trailing Devanagari cur-word (`5 करोड़ रुपये`, `५०० रुपये`) is included in the span; Latin "rupees" is not used in positives.
6. Sentence-final punctuation and the danda are excluded; the `.` of `Rs.` is included.
7. `value` is the exact decimal string in rupees (1.5 crore = "15000000"); decimals keep written precision (`4500.00`).
8. Amounts are listed in order of appearance; `hard_negative` and `out_of_scope` have `amounts == []`.
9. `hard_negative`: numbers that look amount-like but are not (phones, dates, OTPs, "5 kg", %, "Cr" as abbreviation, counts like 1,50,000 devotees).
10. `out_of_scope`: genuine amounts the documented v0.1 limits exclude (negatives, डेढ़/सव्वा/spoken words, `hazaar`, non-INR currencies). Gold is `[]` deliberately so scoring shows what is NOT handled; report it separately, do not treat hits as regressions.
