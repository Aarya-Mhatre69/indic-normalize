import pytest
from hypothesis import given
from hypothesis import strategies as st

from indic_normalize import Script, ScriptSpan, detect_script, script_spans


@pytest.mark.parametrize(
    "text,expected",
    [
        ("hello world", Script.LATIN),
        ("नमस्ते दुनिया", Script.DEVANAGARI),
        ("বাংলা", Script.BENGALI),
        ("ਪੰਜਾਬੀ", Script.GURMUKHI),
        ("ગુજરાતી", Script.GUJARATI),
        ("ଓଡ଼ିଆ", Script.ODIA),
        ("தமிழ்", Script.TAMIL),
        ("తెలుగు", Script.TELUGU),
        ("ಕನ್ನಡ", Script.KANNADA),
        ("മലയാളം", Script.MALAYALAM),
        ("", Script.NONE),
        ("   ", Script.NONE),
        ("12345 !?, ", Script.NONE),
        ("१२३ ।", Script.NONE),
        ("hello नमस्ते", Script.MIXED),
        ("தமிழ் తెలుగు", Script.MIXED),
    ],
)
def test_detect_examples(text, expected):
    assert detect_script(text) is expected


def test_mixed_is_enum_member():
    assert isinstance(Script.MIXED, Script)


def test_script_is_str_enum_with_all_members():
    assert isinstance(Script.LATIN, str)
    for name in [
        "LATIN",
        "DEVANAGARI",
        "BENGALI",
        "GURMUKHI",
        "GUJARATI",
        "ODIA",
        "TAMIL",
        "TELUGU",
        "KANNADA",
        "MALAYALAM",
        "OTHER",
        "MIXED",
        "NONE",
    ]:
        assert hasattr(Script, name)


def test_digits_punct_danda_do_not_count_as_other_script():
    assert detect_script("नमस्ते 123, ।") is Script.DEVANAGARI
    assert detect_script("hello 123 ।") is Script.LATIN
    assert detect_script("hello ॥ world") is Script.LATIN


def test_indic_combining_marks_stay_with_script():
    assert detect_script("कि") is Script.DEVANAGARI
    assert detect_script("हिंदी") is Script.DEVANAGARI
    assert detect_script("क्ष") is Script.DEVANAGARI
    assert detect_script("क्‍ष") is Script.DEVANAGARI


def test_other_script():
    assert detect_script("日本語") is Script.OTHER


def test_script_spans_example():
    text = "मेरा name है"
    spans = script_spans(text)
    assert all(isinstance(s, ScriptSpan) for s in spans)
    scripts = {s.script for s in spans}
    assert Script.LATIN in scripts and Script.DEVANAGARI in scripts
    for s in spans:
        assert text[s.start : s.end] == s.text


def test_script_spans_empty():
    assert script_spans("") == []


def test_spans_contiguous_and_cover():
    text = "Hello नमस्ते, 123 world। ok"
    spans = script_spans(text)
    assert spans[0].start == 0
    assert spans[-1].end == len(text)
    for a, b in zip(spans, spans[1:], strict=False):
        assert a.end == b.start
    assert "".join(s.text for s in spans) == text


def test_spans_latin_hindi_split():
    text = "abc कखग"
    spans = script_spans(text)
    assert any(s.script is Script.LATIN and s.text.startswith("abc") for s in spans)
    assert any(s.script is Script.DEVANAGARI and s.text.endswith("कखग") for s in spans)


def test_matra_stays_in_devanagari_span():
    text = "hi कि"
    spans = script_spans(text)
    dev = [s for s in spans if s.script is Script.DEVANAGARI]
    assert dev and dev[-1].text.endswith("कि")


@given(st.text())
def test_spans_property(text):
    spans = script_spans(text)
    assert "".join(s.text for s in spans) == text
    pos = 0
    for s in spans:
        assert s.start == pos and s.end > s.start
        assert text[s.start : s.end] == s.text
        pos = s.end
    assert pos == len(text)


@given(st.text())
def test_detect_never_raises(text):
    assert isinstance(detect_script(text), Script)


@given(st.text(alphabet="abcxyz XYZ"))
def test_latin_only_property(text):
    expected = Script.LATIN if any(c.isalpha() for c in text) else Script.NONE
    assert detect_script(text) is expected
