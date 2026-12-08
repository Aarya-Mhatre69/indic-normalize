"""Evaluate amount extraction on the gold set against a naive-regex baseline.

Run:  uv run python benchmarks/run_eval.py [--json results.json]

Matching rule: a prediction is a true positive if its value equals a gold value AND its
span overlaps that gold span; each gold item can be matched once. Everything else predicted
is a false positive; unmatched gold items are false negatives.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import time
from collections import defaultdict
from collections.abc import Callable
from decimal import Decimal, InvalidOperation
from pathlib import Path

from indic_normalize import find_amounts

GOLD = Path(__file__).with_name("gold_amounts.jsonl")

Span = tuple[int, int, Decimal]  # start, end, value

_UNITS = {
    "thousand": Decimal(10**3), "k": Decimal(10**3),
    "lakh": Decimal(10**5), "lakhs": Decimal(10**5), "lac": Decimal(10**5), "l": Decimal(10**5),
    "crore": Decimal(10**7), "crores": Decimal(10**7), "cr": Decimal(10**7),
    "arab": Decimal(10**9),
}  # fmt: skip

# What a developer typically writes first: ASCII digits, currency marker required OR English unit,
# English units only. Deliberately reasonable, not a strawman.
_NAIVE = re.compile(
    r"(?:(?:₹|Rs\.?|INR)\s*)?(\d[\d,]*(?:\.\d+)?)\s*(thousand|lakhs?|lac|crores?|cr|arab|[kKlL])?"
    r"(?![A-Za-z0-9])",
    re.IGNORECASE,
)


def naive_find(text: str) -> list[Span]:
    out: list[Span] = []
    for m in _NAIVE.finditer(text):
        has_cur = m.group(0).lstrip()[:1] in "₹" or m.group(0).lower().startswith(("rs", "inr"))
        unit = (m.group(2) or "").lower()
        if not has_cur and not unit:
            continue
        try:
            num = Decimal(m.group(1).replace(",", ""))
        except InvalidOperation:
            continue
        out.append((m.start(), m.end(), num * _UNITS.get(unit, Decimal(1))))
    return out


def ours_find(text: str) -> list[Span]:
    return [(a.start, a.end, a.value) for a in find_amounts(text)]


SYSTEMS: dict[str, Callable[[str], list[Span]]] = {
    "naive-regex": naive_find,
    "indic-normalize": ours_find,
}


def load_gold() -> list[dict]:  # type: ignore[type-arg]
    rows = []
    for line in GOLD.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def gold_spans(row: dict) -> list[Span]:  # type: ignore[type-arg]
    spans, pos = [], 0
    for a in row["amounts"]:
        i = row["text"].find(a["surface"], pos)
        if i < 0:
            raise ValueError(f"surface not found in {row['id']}: {a['surface']!r}")
        spans.append((i, i + len(a["surface"]), Decimal(a["value"])))
        pos = i + len(a["surface"])
    return spans


def score(pred: list[Span], gold: list[Span]) -> tuple[int, int, int]:
    used: set[int] = set()
    tp = 0
    for ps, pe, pv in pred:
        for gi, (gs, ge, gv) in enumerate(gold):
            if gi not in used and pv == gv and ps < ge and gs < pe:
                used.add(gi)
                tp += 1
                break
    return tp, len(pred) - tp, len(gold) - tp


def prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    p = tp / (tp + fp) if tp + fp else 1.0
    r = tp / (tp + fn) if tp + fn else 1.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", help="write machine-readable results here")
    args = ap.parse_args()
    rows = load_gold()
    results: dict[str, dict] = {}  # type: ignore[type-arg]
    for name, fn in SYSTEMS.items():
        per_cat: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
        total = [0, 0, 0]
        text_ok = text_n = 0
        for row in rows:
            gold = gold_spans(row)
            pred = fn(row["text"])
            tp, fp, fn_ = score(pred, gold)
            for acc in (per_cat[row["category"]], total):
                acc[0] += tp
                acc[1] += fp
                acc[2] += fn_
            text_n += 1
            text_ok += (fp == 0 and fn_ == 0)
        lat = []
        for row in rows:
            t0 = time.perf_counter()
            fn(row["text"])
            lat.append((time.perf_counter() - t0) * 1e6)
        p, r, f = prf(*total)
        results[name] = {
            "precision": p, "recall": r, "f1": f,
            "exact_text_accuracy": text_ok / text_n,
            "median_latency_us": statistics.median(lat),
            "per_category": {c: dict(zip(("tp", "fp", "fn"), v, strict=True),
                                     **dict(zip(("p", "r", "f1"), prf(*v), strict=True)))
                             for c, v in sorted(per_cat.items())},
        }  # fmt: skip
    print(f"gold items: {len(rows)}   gold amounts: {sum(len(r['amounts']) for r in rows)}\n")
    for name, res in results.items():
        print(f"{name}: P={res['precision']:.3f} R={res['recall']:.3f} F1={res['f1']:.3f} "
              f"exact-text={res['exact_text_accuracy']:.3f} "
              f"median={res['median_latency_us']:.1f}us")
        for c, v in res["per_category"].items():
            print(f"    {c:22s} tp={v['tp']:3d} fp={v['fp']:3d} fn={v['fn']:3d} "
                  f"P={v['p']:.2f} R={v['r']:.2f}")
        print()
    if args.json:
        Path(args.json).write_text(json.dumps(results, indent=2, ensure_ascii=False), "utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
