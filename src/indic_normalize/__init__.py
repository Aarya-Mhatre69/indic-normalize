"""Normalisation toolkit for mixed Hindi / Marathi / English text."""

from indic_normalize.amounts import Amount, find_amounts, parse_indian_amount
from indic_normalize.clean import clean_for_nlp
from indic_normalize.numerals import normalize_numerals
from indic_normalize.scripts import Script, ScriptSpan, detect_script, script_spans

__all__ = [
    "Amount",
    "Script",
    "ScriptSpan",
    "clean_for_nlp",
    "detect_script",
    "find_amounts",
    "normalize_numerals",
    "parse_indian_amount",
    "script_spans",
]
