# Flashcard Learning App

Create digital flashcards for memorizing definitions, formulas, and concepts. Data is stored in `flashcards.json` next to the code. Use it from the
command line or from the web app below. The project ships with a
small amount of realistic demo data so the interface is not empty
on first run.

## Web app

```bash
cd flashcard-learning-app
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser. Create decks and cards; study the cards that are due, reveal answers and mark whether you knew them; spaced repetition schedules the next review; see mastery and accuracy per deck. Set the `PORT`
environment variable to run on a different port.

## Requirements

- Python 3.12+
- Flask (for the web app only; see `requirements.txt`)

## Command line

```bash
cd flashcard-learning-app
python3 flashcards.py --help
```

## Commands

### Decks and cards

```bash
python3 flashcards.py deck add --name "Python Basics" --description "Core Python definitions"
python3 flashcards.py deck list
python3 flashcards.py card add --deck 1 --front "What does 'def' do?" --back "It defines a function."
python3 flashcards.py card list --deck 1
python3 flashcards.py card edit --id 2 --back "New answer"
python3 flashcards.py card delete --id 2
```

### Study

```bash
python3 flashcards.py due
python3 flashcards.py due --deck 1
python3 flashcards.py study
python3 flashcards.py study --deck 1
```

## Tests

```bash
pip install pytest
python3 -m pytest tests/ -q
```

## Data

Data is saved in `flashcards.json` in this folder: decks and cards with review history. Spaced repetition: a card answered "known" comes back after 1, 3, 7, 14, then 30 days; a card answered "unknown" comes back the next day.
