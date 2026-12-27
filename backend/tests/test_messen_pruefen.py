"""Tests der Prüffunktionen des Messskripts, auch für den Fall, dass die KI falsch liegt."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from messen import pruefen as p  # noqa: E402

TEXT = "Receipt No. 4711\nAmount received: $ 1,234.50\nDate received: March 23, 1940\nGulf Coast Development Co"


def test_quote_ignores_whitespace_and_case():
    assert p.quote_in_text("gulf coast  development co", TEXT)
    assert not p.quote_in_text("Texas Oil Corp", TEXT)
    assert not p.quote_in_text("", TEXT)


def test_amount_in_text_accepts_common_spellings():
    assert p.amount_in_text(1234.50, TEXT)
    assert not p.amount_in_text(999.0, TEXT)


def test_values_match_compares_numbers_as_numbers():
    assert p.values_match("10", "10.00")
    assert p.values_match("Gulf Coast Development Co.", "gulf coast development co")
    assert not p.values_match("South Dakota", "North Dakota")


def test_classify_correct_answer():
    assert (
        p.classify_field("Gulf Coast Development Co", "Gulf Coast Development Co", "Gulf Coast Development Co", TEXT)
        == "richtig"
    )


def test_classify_invented_value_is_detected():
    # Das Modell erfindet einen Betrag, der nirgends im Text steht
    assert p.classify_field("999.00", "Amount received: 999.00", "1234.50", TEXT) == "erfunden"


def test_classify_wrong_but_present_value():
    # Falsche Stelle gelesen: Wert steht im Text, Zitat auch
    assert p.classify_field("4711", "Receipt No. 4711", "1234.50", TEXT) == "falsch"


def test_classify_uncertain_when_quote_missing():
    # Wert steht im Text, das Zitat aber nicht: Mensch muss prüfen
    assert p.classify_field("4711", "Receipt number is 4711 here", "1234.50", TEXT) == "unsicher"


def test_flagged_uncertain():
    assert p.flagged_uncertain("999.00", "Amount received: 999.00", TEXT)
    assert not p.flagged_uncertain("4711", "Receipt No. 4711", TEXT)


def test_contains_match_for_labelled_gold():
    assert p.contains_match("Johnny Pope", "Buyer :Johnny Pope\n2929 Hickman Cove")
    assert not p.contains_match("Jane Roe", "Buyer :Johnny Pope")


def test_text_similarity_range():
    assert p.text_similarity("Hello world", "hello  world") == 1.0
    assert p.text_similarity("abc", "xyz") < 0.2


def test_values_missing_in_reference_finds_invented_number():
    assert p.values_missing_in_reference("Total 1,234.50 und 99.99", "Total 1,234.50") == ["99.99"]


def test_typographic_apostrophe_is_equal():
    assert p.values_match("FEMA's plan", "FEMA\u2019s plan")


def test_classify_empty_answer_is_not_invented():
    assert p.classify_field("leer", "leer", "filled", TEXT) == "leer"
