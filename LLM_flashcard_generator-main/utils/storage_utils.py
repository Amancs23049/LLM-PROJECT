import json
import os
from datetime import datetime

STORAGE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "flashcard_decks")


def ensure_storage_dir():
    os.makedirs(STORAGE_DIR, exist_ok=True)


def _deck_path(deck_name: str) -> str:
    safe = deck_name.replace(" ", "_").replace("/", "-")
    return os.path.join(STORAGE_DIR, f"{safe}.json")


def save_deck(deck_name: str, flashcards: list, source: str = "manual", topic: str = "General") -> str:
    ensure_storage_dir()
    deck = {
        "name": deck_name,
        "source": source,
        "topic": topic,
        "created_at": datetime.now().isoformat(),
        "cards": flashcards,
        "stats": {
            "total": len(flashcards),
            "reviewed": 0,
            "easy": 0,
            "medium": 0,
            "hard": 0,
        },
    }
    path = _deck_path(deck_name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(deck, f, indent=2, ensure_ascii=False)
    return path


def load_all_decks() -> list:
    ensure_storage_dir()
    decks = []
    for fname in os.listdir(STORAGE_DIR):
        if fname.endswith(".json"):
            try:
                with open(os.path.join(STORAGE_DIR, fname), encoding="utf-8") as f:
                    decks.append(json.load(f))
            except Exception:
                pass
    return decks


def load_deck(deck_name: str) -> dict | None:
    path = _deck_path(deck_name)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return None


def delete_deck(deck_name: str) -> bool:
    path = _deck_path(deck_name)
    if os.path.exists(path):
        os.remove(path)
        return True
    return False


def update_deck_stats(deck_name: str, card_ratings: list) -> None:
    deck = load_deck(deck_name)
    if deck:
        deck["stats"]["reviewed"] = len(card_ratings)
        deck["stats"]["easy"] = card_ratings.count("Easy")
        deck["stats"]["medium"] = card_ratings.count("Medium")
        deck["stats"]["hard"] = card_ratings.count("Hard")
        with open(_deck_path(deck_name), "w", encoding="utf-8") as f:
            json.dump(deck, f, indent=2, ensure_ascii=False)
