#!/usr/bin/env python3
"""Flashcard Learning App — web UI (Flask).

Reuses the logic in flashcards.py; this file only adds HTTP routes
and pages. Run it with:

    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000 in your browser.
Set the PORT environment variable to use a different port.
The command-line app still works: python3 flashcards.py --help
"""

import os
import sys

from flask import Flask, flash, redirect, render_template, request, url_for

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import flashcards

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")

APP_NAME = "Flashcard Learning App"
APP_TAGLINE = "Memorise definitions, formulas and concepts"


@app.context_processor
def inject_globals():
    return {"app_name": APP_NAME, "app_tagline": APP_TAGLINE}


@app.route("/")
def index():
    data = flashcards.load_data()
    decks = []
    for deck in data["decks"]:
        decks.append({**deck, **flashcards.deck_stats(deck["id"])})
    return render_template("index.html", stats=flashcards.stats(),
                           decks=decks)


@app.route("/deck/add", methods=["POST"])
def add_deck():
    try:
        deck = flashcards.add_deck(request.form.get("name", ""),
                                   request.form.get("description", ""))
        flash(f"Added deck [{deck['id']}] {deck['name']}.", "success")
    except flashcards.FlashcardError as exc:
        flash(str(exc), "error")
    return redirect(url_for("index"))


@app.route("/deck/<int:deck_id>")
def deck_detail(deck_id):
    data = flashcards.load_data()
    deck = next((d for d in data["decks"] if d["id"] == deck_id), None)
    if deck is None:
        flash(f"No deck with id {deck_id}.", "error")
        return redirect(url_for("index"))
    return render_template("deck.html", deck=deck,
                           cards=flashcards.cards_in_deck(deck_id),
                           deck_stats=flashcards.deck_stats(deck_id))


@app.route("/deck/<int:deck_id>/delete", methods=["POST"])
def delete_deck(deck_id):
    try:
        deck = flashcards.delete_deck(deck_id)
        flash(f"Deleted deck [{deck['id']}] {deck['name']}.", "success")
    except flashcards.FlashcardError as exc:
        flash(str(exc), "error")
    return redirect(url_for("index"))


@app.route("/deck/<int:deck_id>/card/add", methods=["POST"])
def add_card(deck_id):
    try:
        card = flashcards.add_card(deck_id, request.form.get("front", ""),
                                   request.form.get("back", ""))
        flash(f"Added card [{card['id']}] — due for review now.",
              "success")
    except flashcards.FlashcardError as exc:
        flash(str(exc), "error")
    return redirect(url_for("deck_detail", deck_id=deck_id))


@app.route("/card/<int:card_id>/edit", methods=["POST"])
def edit_card(card_id):
    data = flashcards.load_data()
    card = next((c for c in data["cards"] if c["id"] == card_id), None)
    if card is None:
        flash(f"No card with id {card_id}.", "error")
        return redirect(url_for("index"))
    try:
        flashcards.edit_card(card_id, request.form.get("front"),
                             request.form.get("back"))
        flash(f"Updated card [{card_id}].", "success")
    except flashcards.FlashcardError as exc:
        flash(str(exc), "error")
    return redirect(url_for("deck_detail", deck_id=card["deck_id"]))


@app.route("/card/<int:card_id>/delete", methods=["POST"])
def delete_card(card_id):
    data = flashcards.load_data()
    card = next((c for c in data["cards"] if c["id"] == card_id), None)
    if card is None:
        flash(f"No card with id {card_id}.", "error")
        return redirect(url_for("index"))
    try:
        flashcards.delete_card(card_id)
        flash(f"Deleted card [{card_id}].", "success")
    except flashcards.FlashcardError as exc:
        flash(str(exc), "error")
    return redirect(url_for("deck_detail", deck_id=card["deck_id"]))


@app.route("/study")
def study():
    deck_id = request.args.get("deck", type=int)
    cards = flashcards.study_session(deck_id, shuffle=False)
    data = flashcards.load_data()
    deck = next((d for d in data["decks"] if d["id"] == deck_id), None) \
        if deck_id else None
    return render_template("study.html", cards=cards, deck=deck,
                           deck_id=deck_id)


@app.route("/card/<int:card_id>/review", methods=["POST"])
def review(card_id):
    try:
        known = request.form.get("known") == "yes"
        card = flashcards.review_card(card_id, known)
        flash(f"Card reviewed — next review {card['next_review']}.",
              "success")
    except flashcards.FlashcardError as exc:
        flash(str(exc), "error")
    deck_id = request.form.get("deck_id", type=int)
    if deck_id:
        return redirect(url_for("study", deck=deck_id))
    return redirect(url_for("study"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port)
