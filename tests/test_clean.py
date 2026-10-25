import unicodedata

import pytest
from hypothesis import given
from hypothesis import strategies as st

from indic_normalize import clean_for_nlp

ZWJ, ZWNJ = "‍", "‌"


def test_nfc():
    assert clean_for_nlp("é") == "é"


def test_zero_width_always_removed():
    assert clean_for_nlp("a​b﻿c⁠d") == "abcd"
    assert clean_for_nlp("नम​स्ते") == "नमस्ते"


def test_whitespace_collapse_and_strip():
    assert clean_for_nlp("  a \t\n b  c  ") == "a b c"
    assert clean_for_nlp("   ") == ""
    assert clean_for_nlp("") == ""


def test_danda_preserved():
    assert clean_for_nlp("राम ने कहा। ठीक है॥") == "राम ने कहा। ठीक है॥"


def test_numerals_normalized():
    assert clean_for_nlp("₹ १,५०,०००") == "₹ 1,50,000"


def test_fold_nukta_default():
    pairs = zip(
        "क़ख़ग़ज़ड़ढ़फ़य़",
        "कखगजडढफय",
        strict=False,
    )
    for pre, base in pairs:
        assert clean_for_nlp(pre) == base + "़"
        assert clean_for_nlp(pre, fold_nukta=True) == base + "़"


def test_fold_nukta_already_decomposed_untouched():
    assert clean_for_nlp("ड़") == "ड़"


def test_fold_nukta_disabled_returns_string():
    out = clean_for_nlp("क़ x", fold_nukta=False)
    assert isinstance(out, str) and out.endswith("x")


def test_joiners_kept_in_conjunct():
    for s in ("क्" + ZWJ + "ष", "क्" + ZWNJ + "ष", "नमस्" + ZWNJ + "ते", "क" + ZWJ):
        assert clean_for_nlp(s) == s


def test_joiners_removed_when_keep_false():
    s = "क्" + ZWJ + "ष and क्" + ZWNJ + "ष"
    out = clean_for_nlp(s, keep_joiners=False)
    assert ZWJ not in out and ZWNJ not in out
    assert out == "क्ष and क्ष"


def test_joiners_removed_when_not_adjacent_to_indic():
    assert clean_for_nlp("a" + ZWJ + "b") == "ab"
    assert clean_for_nlp("a" + ZWNJ + "b") == "ab"
    assert clean_for_nlp("1" + ZWJ + "2") == "12"
    assert clean_for_nlp(ZWJ) == ""
    assert clean_for_nlp(" " + ZWNJ + " ") == ""


def test_joiner_sequence_survives_whitespace_collapse():
    assert clean_for_nlp("क्" + ZWJ + "ष   है") == "क्" + ZWJ + "ष है"


def test_mixed_sentence():
    s = "  मेरा​ name   है Aarya।\t मेरे पास ५ कारें हैं  "
    assert clean_for_nlp(s) == "मेरा name है Aarya। मेरे पास 5 कारें हैं"


def test_other_indic_script_joiner_kept():
    s = "ক্" + ZWNJ + "ষ"
    assert clean_for_nlp(s) == s


@pytest.mark.parametrize("kj", [True, False])
@pytest.mark.parametrize("fn", [True, False])
@given(st.text())
def test_idempotent_flags(kj, fn, text):
    once = clean_for_nlp(text, keep_joiners=kj, fold_nukta=fn)
    assert clean_for_nlp(once, keep_joiners=kj, fold_nukta=fn) == once


@given(st.text())
def test_idempotent_default(text):
    once = clean_for_nlp(text)
    assert clean_for_nlp(once) == once


_deva = st.sampled_from(list("कखगषत््ािीं") + [ZWJ, ZWNJ, " ", "​", "a", "१", "क़", "।"])


@given(st.lists(_deva, max_size=40).map("".join))
def test_idempotent_indic_heavy(text):
    once = clean_for_nlp(text)
    assert clean_for_nlp(once) == once


@given(st.text())
def test_output_invariants(text):
    out = clean_for_nlp(text)
    assert out == out.strip()
    assert "  " not in out
    assert not any(c in out for c in "​﻿⁠")
    assert all(not c.isspace() or c == " " for c in out)
    assert all(unicodedata.category(c) != "Nd" or c in "0123456789" for c in out)


@given(st.text())
def test_keep_joiners_false_has_no_joiners(text):
    out = clean_for_nlp(text, keep_joiners=False)
    assert ZWJ not in out and ZWNJ not in out
