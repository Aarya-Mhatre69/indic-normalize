import dataclasses
from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from indic_normalize import Amount, find_amounts, parse_indian_amount

D = Decimal


@pytest.mark.parametrize(
    "text,value",
    [
        ("1.5 crore", D("15000000")),
        ("₹1.5 crore", D("15000000")),
        ("₹ 500", D("500")),
        ("₹500", D("500")),
        ("Rs 500", D("500")),
        ("Rs. 500", D("500")),
        ("INR 500", D("500")),
        ("1,50,000", D("150000")),
        ("150,000", D("150000")),
        ("₹1,50,000", D("150000")),
        ("₹ १,५०,०००", D("150000")),
        ("2 lakh", D("200000")),
        ("2 lakhs", D("200000")),
        ("2 lac", D("200000")),
        ("2 lacs", D("200000")),
        ("2L", D("200000")),
        ("2l", D("200000")),
        ("5k", D("5000")),
        ("5K", D("5000")),
        ("5 thousand", D("5000")),
        ("3 crores", D("30000000")),
        ("3 cr", D("30000000")),
        ("3 cr.", D("30000000")),
        ("3 Crore", D("30000000")),
        ("1 arab", D("1000000000")),
        ("2 arabs", D("2000000000")),
        ("२ लाख", D("200000")),
        ("5 हजार", D("5000")),
        ("5 हज़ार", D("5000")),
        ("३ करोड़", D("30000000")),
        ("३ करोड", D("30000000")),
        ("३ कोटी", D("30000000")),
        ("१ अरब", D("1000000000")),
        ("१ अब्ज", D("1000000000")),
        ("रु 500", D("500")),
        ("रु. 500", D("500")),
        ("500 रुपये", D("500")),
        ("500 रुपए", D("500")),
        ("500 रूपये", D("500")),
        ("2.5 lakh", D("250000")),
        ("0.1 lakh", D("10000")),
        ("1.1 crore", D("11000000")),
        ("0.07 crore", D("700000")),
        ("12.34 thousand", D("12340")),
    ],
)
def test_parse_examples(text, value):
    a = parse_indian_amount(text)
    assert isinstance(a, Amount)
    assert a.value == value
    assert isinstance(a.value, Decimal)
    assert a.currency == "INR"


def test_parse_whole_string_offsets():
    a = parse_indian_amount("₹ 500")
    assert a.start == 0 and a.end == len("₹ 500")
    assert a.text == "₹ 500"


@pytest.mark.parametrize(
    "bad",
    [
        "",
        "lakh",
        "crore",
        "abc",
        "page 12 foo",
        "₹",
        "1,2,3",
        "12,34,5",
        "1,5000",
        "5 k",
        "2 L",
        "hello 500",
        "500 hello",
        "1,50,000 and more",
        "-500",
        "(500)",
    ],
)
def test_parse_rejects(bad):
    with pytest.raises(ValueError):
        parse_indian_amount(bad)


def test_float_artefacts_absent():
    assert parse_indian_amount("1.1 crore").value == D("11000000")
    assert parse_indian_amount("0.3 lakh").value == D("30000")
    assert str(parse_indian_amount("₹0.1").value) == "0.1"


def test_find_amounts_example():
    text = "He paid ₹1.5 crore for the flat on page 12."
    res = find_amounts(text)
    assert len(res) == 1
    a = res[0]
    assert a.value == D("15000000")
    assert text[a.start : a.end] == a.text
    assert "1.5" in a.text and "crore" in a.text


@pytest.mark.parametrize(
    "t",
    [
        "page 12",
        "see page 12 and chapter 3",
        "Page 12.",
        "room 404, floor 3",
        "in 2024 we",
        "१२ पन्ने",
        "lakh",
        "the crore of",
        "lakh crore arab",
    ],
)
def test_no_amount(t):
    assert find_amounts(t) == []


def test_single_letter_units_need_gluing():
    assert find_amounts("I have 5 k things") == []
    assert find_amounts("room 2 L tank") == []
    assert [a.value for a in find_amounts("budget 5k total")] == [D("5000")]
    assert [a.value for a in find_amounts("budget 2L total")] == [D("200000")]


def test_multiple_in_order_non_overlapping():
    text = "Rs 500 then ₹2 lakh and 3 crore rupees, finally 5 हजार रुपये."
    res = find_amounts(text)
    assert [a.value for a in res] == [D("500"), D("200000"), D("30000000"), D("5000")]
    for a, b in zip(res, res[1:], strict=False):
        assert a.end <= b.start
    for a in res:
        assert text[a.start : a.end] == a.text
        assert a.currency == "INR"


def test_spans_index_original_with_devanagari_digits():
    text = "मैंने ₹ १,५०,००० दिए और २ लाख रुपये भी"
    res = find_amounts(text)
    assert [a.value for a in res] == [D("150000"), D("200000")]
    for a in res:
        assert text[a.start : a.end] == a.text


def test_mixed_hindi_english_sentence():
    text = "कीमत है Rs. 2,50,000 और EMI 5k per month, कुल ३ करोड़ रुपये।"
    vals = [a.value for a in find_amounts(text)]
    assert vals == [D("250000"), D("5000"), D("30000000")]


def test_currency_suffix_with_number():
    assert [a.value for a in find_amounts("pay 500 रुपये today")] == [D("500")]


def test_invalid_grouping_only_leading_valid_part():
    res = find_amounts("₹1,5000")
    assert [a.value for a in res] in ([D("1")], [])
    assert D("15000") not in [a.value for a in res]


def test_valid_groupings_in_text():
    assert [a.value for a in find_amounts("₹1,50,000")] == [D("150000")]
    assert [a.value for a in find_amounts("₹150,000")] == [D("150000")]
    assert [a.value for a in find_amounts("₹12,34,56,789")] == [D("123456789")]
    assert [a.value for a in find_amounts("₹1,234")] == [D("1234")]


def test_amount_is_frozen():
    a = parse_indian_amount("₹5")
    with pytest.raises(dataclasses.FrozenInstanceError):
        a.value = D("1")  # type: ignore[misc]


@given(st.text())
def test_find_never_raises_arbitrary(text):
    last = 0
    for a in find_amounts(text):
        assert 0 <= a.start < a.end <= len(text)
        assert a.start >= last
        assert text[a.start : a.end] == a.text
        assert isinstance(a.value, Decimal)
        last = a.end


_tok = st.sampled_from(
    list("₹0123456789,. ")
    + ["Rs", "lakh", "crore", "k", "L", "रुपये", "हजार", "१२", "cr.", "INR", "\n", "page ", "x"]
)


@given(st.lists(_tok, max_size=30).map("".join))
def test_find_never_raises_amount_like(text):
    last = 0
    for a in find_amounts(text):
        assert text[a.start : a.end] == a.text
        assert a.start >= last
        last = a.end


@given(st.integers(min_value=0, max_value=10**12))
def test_western_grouping_roundtrip(n):
    assert parse_indian_amount(f"₹{n:,}").value == D(n)


def _indian(n: int) -> str:
    s = str(n)
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts + [tail])


@given(st.integers(min_value=0, max_value=10**12))
def test_indian_grouping_roundtrip(n):
    assert parse_indian_amount(f"₹{_indian(n)}").value == D(n)
    assert [a.value for a in find_amounts(f"paid ₹{_indian(n)} yesterday")] == [D(n)]


@given(
    st.integers(min_value=0, max_value=10**6),
    st.integers(min_value=0, max_value=99),
    st.sampled_from([("lakh", 10**5), ("crore", 10**7), ("thousand", 10**3), ("arab", 10**9)]),
)
def test_decimal_exact(whole, frac, unit):
    name, mult = unit
    got = parse_indian_amount(f"{whole}.{frac:02d} {name}").value
    assert got == D(f"{whole}.{frac:02d}") * mult
    assert got == D(whole * 100 + frac) * mult / 100
    assert D(str(got)) == got


@given(st.integers(min_value=0, max_value=10**6))
def test_devanagari_digits_equal_ascii(n):
    deva = str(n).translate(str.maketrans("0123456789", "०१२३४५६७८९"))
    assert parse_indian_amount(f"₹{deva}").value == parse_indian_amount(f"₹{n}").value


def test_fractional_result_stays_exact():
    assert parse_indian_amount("1.2345 thousand").value == D("1234.5")


# Found on real Maharashtra GRs (2026-12-06): Marathi "लक्ष" = lakh, and "रुपये" before the number.
@pytest.mark.parametrize(
    ("text", "surface", "value"),
    [
        ("रु. 150.00 लक्ष मंजूर", "रु. 150.00 लक्ष", "15000000"),
        ("रु. 1,234.56 लक्ष", "रु. 1,234.56 लक्ष", "123456000"),
        ("रुपये २५,००,०००/- इतका", "रुपये २५,००,०००", "2500000"),
        ("रुपये ५ कोटी", "रुपये ५ कोटी", "50000000"),
        ("रु.10,50,000/-", "रु.10,50,000", "1050000"),
    ],
)
def test_gr_marathi_phrasing(text, surface, value):
    (a,) = find_amounts(text)
    assert a.text == surface
    assert a.value == Decimal(value)


def test_lakshya_word_is_not_a_unit():
    # "लक्ष्य" (target) must not be read as लक्ष (lakh).
    assert find_amounts("रु. 5 लक्ष्य") == [Amount(Decimal(5), "INR", 0, 5, "रु. 5")]


@pytest.mark.parametrize(
    ("text", "surface", "value"),
    [
        ("रु.3000 कोटीची शासन हमी", "रु.3000 कोटी", "30000000000"),
        ("रु.3000 कोटीच्या कर्जास", "रु.3000 कोटी", "30000000000"),
        ("रु. 5 लाखांच्या मर्यादेत", "रु. 5 लाख", "500000"),
        ("₹2 कोटींचा निधी", "₹2 कोटी", "20000000"),
        ("५ करोड़ों रुपये", "५ करोड़", "50000000"),
        ("रु. 25 लक्षपर्यंत", "रु. 25 लक्ष", "2500000"),
    ],
)
def test_marathi_case_endings_after_unit(text, surface, value):
    (a,) = find_amounts(text)
    assert (a.text, a.value) == (surface, Decimal(value))


@pytest.mark.parametrize(
    ("text", "value"),
    [("रु.102,15,81,000/-", "1021581000"), ("रु. 102,15,81,000 /-", "1021581000"),
     ("₹1,02,15,81,000", "1021581000"), ("Rs 123,45,678", "12345678")],
)
def test_indian_grouping_with_three_digit_head(text, value):
    (a,) = find_amounts(text)
    assert a.value == Decimal(value)


@pytest.mark.parametrize(
    ("text", "values"),
    [
        ("वेतनश्रेणी रु.56100-177500 अशी", [56100, 177500]),
        ("₹ 56,100 - 1,77,500", [56100, 177500]),
        ("5 ते 10 लाख", [500000, 1000000]),
        ("Rs 5 to 10 crore", [50000000, 100000000]),
        ("रु.5-10 लाख", [500000, 1000000]),
        ("सन 2025-26 मध्ये रु.100", [100]),
        ("रु.500 - 6 महिने", [500]),
        ("प्रभाग 5 - 10 लाख", [1000000]),
        ("रु.100-01.10.2026", [100]),
    ],
)
def test_ranges(text: str, values: list[int]) -> None:
    assert [a.value for a in find_amounts(text)] == [Decimal(v) for v in values]


@pytest.mark.parametrize(
    ("text", "value"),
    [("-₹500", -500), ("₹-500", -500), ("balance: -Rs 1,200", -1200),
     ("(रु. 5 लाख)", 500000)],
)
def test_explicit_negatives_only(text: str, value: int) -> None:
    assert [a.value for a in find_amounts(text)] == [Decimal(value)]


def test_dash_after_rs_is_never_a_minus() -> None:
    assert all(a.value > 0 for a in find_amounts("Rs.-500/-"))


def test_parse_single_negative() -> None:
    assert parse_indian_amount("-₹500").value == Decimal(-500)
    with pytest.raises(ValueError):
        parse_indian_amount("-500")
