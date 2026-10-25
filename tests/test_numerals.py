import unicodedata

import pytest
from hypothesis import given
from hypothesis import strategies as st

from indic_normalize import normalize_numerals

DIGIT_SETS = {
    "devanagari": "०१२३४५६७८९",
    "bengali": "০১২৩৪৫৬৭৮৯",
    "gurmukhi": "੦੧੨੩੪੫੬੭੮੯",
    "gujarati": "૦૧૨૩૪૫૬૭૮૯",
    "odia": "୦୧୨୩୪୫୬୭୮୯",
    "tamil": "௦௧௨௩௪௫௬௭௮௯",
    "telugu": "౦౧౨౩౪౫౬౭౮౯",
    "kannada": "೦೧೨೩೪೫೬೭೮೯",
    "malayalam": "൦൧൨൩൪൫൬൭൮൯",
    "arabic_indic": "٠١٢٣٤٥٦٧٨٩",
    "ext_arabic_indic": "۰۱۲۳۴۵۶۷۸۹",
    "fullwidth": "０１２３４５６７８９",
}


@pytest.mark.parametrize("name", list(DIGIT_SETS))
def test_each_digit_set(name):
    assert normalize_numerals(DIGIT_SETS[name]) == "0123456789"


def test_examples():
    assert normalize_numerals("१२३") == "123"
    assert normalize_numerals("₹ १,५०,०००") == "₹ 1,50,000"
    assert normalize_numerals("abc") == "abc"
    assert normalize_numerals("") == ""
    assert normalize_numerals("मेरे पास ५ किताबें हैं") == "मेरे पास 5 किताबें हैं"


def test_non_digits_unchanged():
    s = "नमस्ते hello । ॥ ₹ 12 .,- ½ ² ① ‍"
    assert normalize_numerals(s) == s


def test_mixed_scripts_digits():
    assert normalize_numerals("১২ ३४ ௫௬") == "12 34 56"


def test_length_preserved_fixed():
    s = "१२३abc٣٤ क्ष ५"
    assert len(normalize_numerals(s)) == len(s)


@given(st.text())
def test_idempotent(text):
    once = normalize_numerals(text)
    assert normalize_numerals(once) == once


@given(st.text())
def test_length_preserved(text):
    assert len(normalize_numerals(text)) == len(text)


@given(st.text())
def test_only_nd_changes(text):
    out = normalize_numerals(text)
    for a, b in zip(text, out, strict=False):
        if a != b:
            assert unicodedata.category(a) == "Nd"
            assert b in "0123456789"
            assert unicodedata.decimal(a) == int(b)


@given(st.text())
def test_no_nonascii_digits_remain(text):
    out = normalize_numerals(text)
    assert all(unicodedata.category(c) != "Nd" or c in "0123456789" for c in out)


@given(st.text(alphabet="".join(DIGIT_SETS.values()), min_size=1))
def test_all_digit_text_becomes_ascii(text):
    out = normalize_numerals(text)
    assert out.isascii() and out.isdigit()
