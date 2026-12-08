"""Parse Indian-style monetary amounts (``₹1.5 crore``, ``Rs. 2,50,000``, ``५० हजार``).

Values are exact :class:`decimal.Decimal`; floats are never used. Digits may be any
Unicode ``Nd`` digit. See ``docs/design.md`` for the grammar.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal, localcontext

__all__ = ["Amount", "find_amounts", "parse_indian_amount"]


@dataclass(frozen=True)
class Amount:
    """A parsed monetary amount with its span in the source text."""

    value: Decimal
    currency: str
    start: int
    end: int
    text: str


def _ci(word: str) -> str:
    """Case-insensitive ASCII-only pattern (avoids e.g. the Kelvin sign matching ``k``)."""
    return "".join(f"[{c.lower()}{c.upper()}]" if c.isalpha() else re.escape(c) for c in word)


# A character that continues a word: letters, and Indic combining marks (re's \w misses them).
_WORD = r"[^\W\d_]|[̀-ͯऀ-ःऺ-ॏ॑-ॗॢॣ]"
_NOT_BEFORE_WORD = rf"(?<!{_WORD})(?<![_\d])"
_NOT_AFTER_WORD = rf"(?!{_WORD}|_)"
_H = r"[^\S\r\n]*"  # horizontal whitespace

_PRE_CUR = rf"(?:₹|रुपये|रुपए|रूपये|रुपया|{_ci('Rs')}\.?|{_ci('INR')}|र[ुू]\.?)"
_SUF_CUR = (
    r"(?:₹|रुपये|रुपए|रूपये|रुपया|"
    rf"{_ci('rupees')}|{_ci('rupee')}|{_ci('Rs')}\.?|{_ci('INR')}|र[ुू]\.?)"
)
_NUM = r"\d+(?:,\d+)*(?:\.\d+)?"

_START = re.compile(rf"{_NOT_BEFORE_WORD}(?:(?P<pre>{_PRE_CUR}){_H})?(?P<num>{_NUM})")
_SUFFIX = re.compile(rf"{_H}(?P<suf>{_SUF_CUR}){_NOT_AFTER_WORD}")

# Marathi/Hindi case endings glued to a unit word ("3000 कोटीची", "5 लाखांच्या", "करोड़ों").
# Matched by lookahead only, so the amount's span still ends at the unit.
_INFLECT = r"(?:ां|ं|ों|ो)?(?:च्या|ची|चा|चे|ने|ना|ला|त|पर्यंत|पेक्षा|पैकी|मध्ये|ही|च)?"

_UNIT = re.compile(
    rf"(?:{_H}(?:"
    rf"(?P<th>{_ci('thousand')}|ह(?:ज़?|ज़)ार)|"
    rf"(?P<la>{_ci('lakhs')}|{_ci('lakh')}|{_ci('lacs')}|{_ci('lac')}|लाख|लक्ष)|"
    rf"(?P<cr>{_ci('crores')}|{_ci('crore')}|{_ci('cr')}\.?|करो(?:ड़?|ड़)|कोटी)|"
    rf"(?P<ar>{_ci('arabs')}|{_ci('arab')}|अरब|अब्ज)"
    rf")|(?P<gk>[kK])|(?P<gl>[lL]))(?:(?={_INFLECT}{_NOT_AFTER_WORD})|{_NOT_AFTER_WORD})"
)

_MULT = {
    "th": Decimal(10**3),
    "gk": Decimal(10**3),
    "la": Decimal(10**5),
    "gl": Decimal(10**5),
    "cr": Decimal(10**7),
    "ar": Decimal(10**9),
}


def _valid_group_count(groups: list[str]) -> int:
    """Longest prefix of digit groups forming valid Indian or western grouping (>= 1)."""
    for k in range(len(groups), 1, -1):
        g = groups[:k]
        head, mid, last = g[0], g[1:-1], g[-1]
        if len(last) != 3:
            continue
        western = len(head) <= 3 and all(len(x) == 3 for x in mid)
        # Head may be 3 digits: GRs write ₹102 crore as 102,15,81,000 (not 1,02,15,81,000).
        indian = len(head) <= 3 and all(len(x) == 2 for x in mid)
        if western or indian:
            return k
    return 1


def _to_ascii_digits(s: str) -> str:
    return "".join(str(unicodedata.decimal(c)) if c.isdigit() else c for c in s)


def _scale(number: Decimal, mult: Decimal, digits: int) -> Decimal:
    with localcontext() as ctx:
        ctx.prec = digits + 32
        result = number * mult
        if result == result.to_integral_value():
            return result.quantize(Decimal(1))
        return result.normalize()


def _build(text: str, m: re.Match[str], *, allow_bare: bool) -> Amount | None:
    """Build an Amount from a ``_START`` match, or None if it is not an amount."""
    raw = m.group("num")
    groups = raw.partition(".")[0].split(",")
    k = _valid_group_count(groups)
    num_text = raw if k == len(groups) else ",".join(groups[:k])
    pos = m.start("num") + len(num_text)
    ascii_num = _to_ascii_digits(num_text.replace(",", ""))
    number = Decimal(ascii_num)
    end = pos
    has_currency = m.group("pre") is not None
    mult: Decimal | None = None

    um = _UNIT.match(text, pos)
    if um is not None:
        key = str(um.lastgroup)
        mult = _MULT[key]
        end = um.end()
    if not has_currency:
        sm = _SUFFIX.match(text, end)
        if sm is not None:
            has_currency = True
            end = sm.end()
    if mult is None and not has_currency and not allow_bare:
        return None
    value = _scale(number, mult, len(ascii_num)) if mult is not None else number
    start = m.start()
    return Amount(value=value, currency="INR", start=start, end=end, text=text[start:end])


def find_amounts(text: str) -> list[Amount]:
    """Return all amounts in running text, in order and non-overlapping.

    A bare number (no currency marker and no unit) is not an amount.
    """
    found: list[Amount] = []
    pos = 0
    while True:
        m = _START.search(text, pos)
        if m is None:
            break
        amt = _build(text, m, allow_bare=False)
        raw_end = m.end("num")
        if amt is None:
            pos = raw_end
        else:
            found.append(amt)
            pos = max(amt.end, raw_end)
    return found


def parse_indian_amount(text: str) -> Amount:
    """Parse a string that is exactly one amount; raise ``ValueError`` otherwise.

    Surrounding whitespace is ignored (offsets still index into ``text``). A bare
    number such as ``"1,50,000"`` is accepted and taken as INR.
    """
    stripped = text.strip()
    offset = len(text) - len(text.lstrip())
    m = _START.match(stripped)
    amt = _build(stripped, m, allow_bare=True) if m is not None else None
    if amt is None or amt.end != len(stripped):
        raise ValueError(f"not a single Indian amount: {text!r}")
    return Amount(
        value=amt.value,
        currency=amt.currency,
        start=amt.start + offset,
        end=amt.end + offset,
        text=amt.text,
    )
