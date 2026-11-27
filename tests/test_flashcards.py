"""Tests for flashcards.py core logic."""

from datetime import date

import pytest

import flashcards
from flashcards import (
    FlashcardError, add_card, add_deck, deck_stats, due_cards,
    next_interval, review_card,
)


@pytest.fixture(autouse=True)
def _tmp_data(tmp_path, monkeypatch):
    monkeypatch.setattr(flashcards, "DATA_FILE",
                        str(tmp_path / "flashcards.json"))
    monkeypatch.setattr(flashcards, "demo_data", flashcards.empty_data)


def test_next_interval_grows_with_streak():
    assert next_interval(0) == 1
    assert next_interval(1) == 3
    assert next_interval(2) == 7
    assert next_interval(99) == 30  # capped at the longest interval


def test_add_card_is_due_immediately():
    deck = add_deck("Python")
    card = add_card(deck["id"], "What is a list?",
                    "An ordered, mutable collection.",
                    date(2026, 11, 27))
    assert card["next_review"] == "2026-11-27"
    assert len(due_cards(deck["id"], date(2026, 11, 27))) == 1


def test_review_known_extends_interval():
    deck = add_deck("Python")
    card = add_card(deck["id"], "Q", "A", date(2026, 11, 27))
    reviewed = review_card(card["id"], True, date(2026, 11, 27))
    assert reviewed["streak"] == 1
    assert reviewed["next_review"] == "2026-11-30"  # 3 days later
    assert due_cards(deck["id"], date(2026, 11, 27)) == []


def test_review_unknown_resets_streak():
    deck = add_deck("Python")
    card = add_card(deck["id"], "Q", "A", date(2026, 11, 27))
    review_card(card["id"], True, date(2026, 11, 27))
    reviewed = review_card(card["id"], False, date(2026, 11, 28))
    assert reviewed["streak"] == 0
    assert reviewed["next_review"] == "2026-11-29"  # 1 day later


def test_deck_stats_and_mastery():
    deck = add_deck("Python")
    card = add_card(deck["id"], "Q", "A", date(2026, 11, 27))
    for _ in range(3):
        review_card(card["id"], True, date(2026, 11, 27))
    stats = deck_stats(deck["id"], date(2026, 11, 27))
    assert stats["total"] == 1
    assert stats["mastered"] == 1
    assert stats["accuracy"] == 100.0


def test_duplicate_deck_rejected():
    add_deck("Python")
    with pytest.raises(FlashcardError):
        add_deck("python")
