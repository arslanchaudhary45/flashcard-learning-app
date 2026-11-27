#!/usr/bin/env python3
"""Flashcard Learning App — digital flashcards for memorising
definitions, formulas and concepts.

Service layer: pure functions owning the data and rules. The CLI and
the Flask app (``app.py``) both call these functions.

Review uses a simple spaced-repetition rule: a card answered
"known" moves to a longer interval (1, 3, 7, 14, 30 days), a card
answered "unknown" goes back to 1 day. Cards whose review date is
today or earlier are due. Data lives in ``flashcards.json`` next to
this file. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from datetime import date, datetime, timedelta

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "flashcards.json")

# Intervals (days) by consecutive "known" streak.
INTERVALS = (1, 3, 7, 14, 30)


class FlashcardError(ValueError):
    """Raised on invalid input or a missing record."""


def demo_data() -> dict:
    """Small realistic demo dataset (clearly marked demo data)."""
    return {
        "decks": [
            {"id": 1, "name": "Python Basics",
             "description": "Core Python definitions and syntax."},
            {"id": 2, "name": "Data Structures",
             "description": "Lists, stacks, queues, trees and graphs."},
            {"id": 3, "name": "Math Formulas",
             "description": "Formulas worth memorising."},
        ],
        "cards": [
            {"id": 1, "deck_id": 1, "front": "What does 'def' do in Python?",
             "back": "It defines a function.", "streak": 1,
             "next_review": "2026-11-27", "reviews": 2, "known": 1},
            {"id": 2, "deck_id": 1, "front": "What is a list in Python?",
             "back": "An ordered, mutable collection of items, written "
                     "with square brackets.", "streak": 0,
             "next_review": "2026-11-27", "reviews": 1, "known": 0},
            {"id": 3, "deck_id": 1, "front": "What does len() return?",
             "back": "The number of items in a container.", "streak": 2,
             "next_review": "2026-11-30", "reviews": 3, "known": 3},
            {"id": 4, "deck_id": 2, "front": "What is a stack?",
             "back": "A last-in, first-out (LIFO) data structure — push "
                     "and pop from the top.", "streak": 0,
             "next_review": "2026-11-27", "reviews": 0, "known": 0},
            {"id": 5, "deck_id": 2, "front": "What is a binary tree?",
             "back": "A tree where each node has at most two children: "
                     "left and right.", "streak": 1,
             "next_review": "2026-11-28", "reviews": 1, "known": 1},
            {"id": 6, "deck_id": 3, "front": "Area of a circle?",
             "back": "A = πr²", "streak": 0,
             "next_review": "2026-11-27", "reviews": 0, "known": 0},
            {"id": 7, "deck_id": 3, "front": "Quadratic formula?",
             "back": "x = (−b ± √(b² − 4ac)) / 2a", "streak": 0,
             "next_review": "2026-11-27", "reviews": 0, "known": 0},
        ],
    }


def empty_data() -> dict:
    """Return an empty store."""
    return {"decks": [], "cards": []}


def load_data() -> dict:
    """Load the store, seeding demo data on first run."""
    if not os.path.exists(DATA_FILE):
        data = demo_data()
        save_data(data)
        return data
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {DATA_FILE} is corrupted; starting fresh.",
                  file=sys.stderr)
            return empty_data()
    for key in empty_data():
        data.setdefault(key, [])
    return data


def save_data(data: dict) -> None:
    """Persist the store as indented JSON."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _next_id(items: list[dict]) -> int:
    return max((i["id"] for i in items), default=0) + 1


def _find(items: list[dict], item_id: int) -> dict | None:
    return next((i for i in items if i["id"] == item_id), None)


def _require(items: list[dict], item_id: int, what: str) -> dict:
    item = _find(items, item_id)
    if item is None:
        raise FlashcardError(f"No {what} with id {item_id}.")
    return item


def _parse(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


# ---------------------------------------------------------------------------
# Decks & cards
# ---------------------------------------------------------------------------

def add_deck(name: str, description: str = "") -> dict:
    """Add a deck and return it."""
    name = (name or "").strip()
    if not name:
        raise FlashcardError("Deck name is required.")
    data = load_data()
    if any(d["name"].lower() == name.lower() for d in data["decks"]):
        raise FlashcardError(f"Deck {name!r} already exists.")
    deck = {"id": _next_id(data["decks"]), "name": name,
            "description": (description or "").strip()}
    data["decks"].append(deck)
    save_data(data)
    return deck


def add_card(deck_id: int, front: str, back: str,
             today: date | None = None) -> dict:
    """Add a card to a deck and return it (due immediately)."""
    front, back = (front or "").strip(), (back or "").strip()
    if not front or not back:
        raise FlashcardError("Both the front and back are required.")
    today = today or date.today()
    data = load_data()
    _require(data["decks"], deck_id, "deck")
    card = {"id": _next_id(data["cards"]), "deck_id": deck_id,
            "front": front, "back": back, "streak": 0,
            "next_review": today.isoformat(), "reviews": 0, "known": 0}
    data["cards"].append(card)
    save_data(data)
    return card


def edit_card(card_id: int, front: str | None = None,
              back: str | None = None) -> dict:
    """Edit a card's front and/or back."""
    data = load_data()
    card = _require(data["cards"], card_id, "card")
    if front is not None:
        front = front.strip()
        if not front:
            raise FlashcardError("Front cannot be blank.")
        card["front"] = front
    if back is not None:
        back = back.strip()
        if not back:
            raise FlashcardError("Back cannot be blank.")
        card["back"] = back
    save_data(data)
    return card


def delete_card(card_id: int) -> dict:
    """Delete a card."""
    data = load_data()
    card = _require(data["cards"], card_id, "card")
    data["cards"].remove(card)
    save_data(data)
    return card


def delete_deck(deck_id: int) -> dict:
    """Delete a deck and all its cards."""
    data = load_data()
    deck = _require(data["decks"], deck_id, "deck")
    data["decks"].remove(deck)
    data["cards"] = [c for c in data["cards"] if c["deck_id"] != deck_id]
    save_data(data)
    return deck


def list_decks() -> list[dict]:
    """Return all decks."""
    return load_data()["decks"]


def cards_in_deck(deck_id: int) -> list[dict]:
    """Return the cards of one deck."""
    data = load_data()
    _require(data["decks"], deck_id, "deck")
    return [c for c in data["cards"] if c["deck_id"] == deck_id]


# ---------------------------------------------------------------------------
# Review (spaced repetition)
# ---------------------------------------------------------------------------

def next_interval(streak: int) -> int:
    """Return the review interval in days for a ``streak``."""
    return INTERVALS[min(streak, len(INTERVALS) - 1)]


def review_card(card_id: int, known: bool,
                today: date | None = None) -> dict:
    """Record a review outcome and schedule the next review."""
    today = today or date.today()
    data = load_data()
    card = _require(data["cards"], card_id, "card")
    card["reviews"] += 1
    if known:
        card["known"] += 1
        card["streak"] += 1
        interval = next_interval(card["streak"])
    else:
        card["streak"] = 0
        interval = INTERVALS[0]
    card["next_review"] = (today + timedelta(days=interval)).isoformat()
    save_data(data)
    return card


def due_cards(deck_id: int | None = None,
              today: date | None = None) -> list[dict]:
    """Return cards due for review (next_review today or earlier)."""
    today = today or date.today()
    cards = load_data()["cards"]
    if deck_id is not None:
        cards = [c for c in cards if c["deck_id"] == deck_id]
    return [c for c in cards if _parse(c["next_review"]) <= today]


def study_session(deck_id: int | None = None, shuffle: bool = True,
                  seed: int | None = None,
                  today: date | None = None) -> list[dict]:
    """Return the due cards for a study session, shuffled by default."""
    cards = due_cards(deck_id, today)
    if shuffle:
        random.Random(seed).shuffle(cards)
    return cards


def deck_stats(deck_id: int, today: date | None = None) -> dict:
    """Return stats for one deck."""
    today = today or date.today()
    cards = cards_in_deck(deck_id)
    due = [c for c in cards if _parse(c["next_review"]) <= today]
    mastered = [c for c in cards if c["streak"] >= 3]
    total_reviews = sum(c["reviews"] for c in cards)
    known = sum(c["known"] for c in cards)
    accuracy = (round(100 * known / total_reviews, 1)
                if total_reviews else None)
    return {"total": len(cards), "due": len(due),
            "mastered": len(mastered), "accuracy": accuracy}


def stats() -> dict[str, int]:
    """Return headline counts."""
    data = load_data()
    return {"decks": len(data["decks"]), "cards": len(data["cards"]),
            "due": len(due_cards())}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def cmd_deck(args) -> int:
    try:
        if args.action == "add":
            d = add_deck(args.name, args.description or "")
            print(f"Added deck [{d['id']}] {d['name']}.")
        elif args.action == "delete":
            d = delete_deck(args.id)
            print(f"Deleted deck [{d['id']}] {d['name']}.")
        else:
            decks = list_decks()
            if not decks:
                print("No decks yet.")
            for d in decks:
                cards = cards_in_deck(d["id"])
                due = len(due_cards(d["id"]))
                print(f"[{d['id']}] {d['name']} — {len(cards)} card(s), "
                      f"{due} due")
    except FlashcardError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_card(args) -> int:
    try:
        if args.action == "add":
            c = add_card(args.deck, args.front, args.back)
            print(f"Added card [{c['id']}] to deck {args.deck}.")
        elif args.action == "edit":
            c = edit_card(args.id, args.front, args.back)
            print(f"Updated card [{c['id']}].")
        elif args.action == "delete":
            c = delete_card(args.id)
            print(f"Deleted card [{c['id']}].")
        else:
            cards = cards_in_deck(args.deck)
            if not cards:
                print("No cards in this deck yet.")
            for c in cards:
                print(f"[{c['id']}] Q: {c['front']}")
                print(f"     A: {c['back']} (streak {c['streak']}, "
                      f"next review {c['next_review']})")
    except FlashcardError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_study(args) -> int:
    try:
        cards = study_session(args.deck, shuffle=True)
        if not cards:
            print("Nothing due — all caught up!")
            return 0
        known_count = 0
        for i, card in enumerate(cards, 1):
            print(f"\nCard {i}/{len(cards)}: {card['front']}")
            input("Press Enter to reveal the answer...")
            print(f"  → {card['back']}")
            while True:
                answer = input("Did you know it? (y/n): ").strip().lower()
                if answer in ("y", "n"):
                    break
                print("Enter y or n.")
            review_card(card["id"], answer == "y")
            known_count += answer == "y"
        print(f"\nSession done: {known_count}/{len(cards)} known.")
    except FlashcardError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_due(args) -> int:
    cards = due_cards(args.deck)
    if not cards:
        print("Nothing due — all caught up!")
        return 0
    print(f"{len(cards)} card(s) due:")
    for c in cards:
        print(f"  [{c['id']}] {c['front']} (deck {c['deck_id']})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="flashcards.py",
        description="Flashcard Learning App — digital flashcards for "
                    "memorising definitions, formulas and concepts.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("deck", help="Add, list or delete decks.")
    p.add_argument("action", choices=("add", "list", "delete"))
    p.add_argument("--name"); p.add_argument("--description")
    p.add_argument("--id", type=int)
    p.set_defaults(func=cmd_deck)

    p = sub.add_parser("card", help="Add, list, edit or delete cards.")
    p.add_argument("action", choices=("add", "list", "edit", "delete"))
    p.add_argument("--deck", type=int)
    p.add_argument("--front"); p.add_argument("--back")
    p.add_argument("--id", type=int)
    p.set_defaults(func=cmd_card)

    p = sub.add_parser("study", help="Study the due cards.")
    p.add_argument("--deck", type=int, help="Study one deck only.")
    p.set_defaults(func=cmd_study)

    p = sub.add_parser("due", help="List cards due for review.")
    p.add_argument("--deck", type=int)
    p.set_defaults(func=cmd_due)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the command-line app."""
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
