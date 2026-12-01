"""Server-owned puzzle data and answer validation for crossword practice."""
import re

CROSSWORD_PUZZLE = {
    "title": "الكلمات المتقاطعة الأولى",
    "size": 3,
    "grid": [
        ["ق", "م", "ر"],
        ["ل", None, "ي"],
        ["م", "ل", "ح"],
    ],
    "clues": [
        {"id": "A1", "direction": "across", "number": 1, "row": 0, "col": 0,
         "length": 3, "text": "نراه في السماء ليلاً."},
        {"id": "A2", "direction": "across", "number": 2, "row": 2, "col": 0,
         "length": 3, "text": "نستخدمه لإضافة النكهة للطعام."},
        {"id": "D1", "direction": "down", "number": 3, "row": 0, "col": 0,
         "length": 3, "text": "نكتب به على الورق."},
        {"id": "D2", "direction": "down", "number": 4, "row": 0, "col": 2,
         "length": 3, "text": "يتحرك في الهواء."},
    ],
    "words": {
        "A1": {"cells": [[0, 0], [0, 1], [0, 2]], "answer": "قمر"},
        "A2": {"cells": [[2, 0], [2, 1], [2, 2]], "answer": "ملح"},
        "D1": {"cells": [[0, 0], [1, 0], [2, 0]], "answer": "قلم"},
        "D2": {"cells": [[0, 2], [1, 2], [2, 2]], "answer": "ريح"},
    },
}

_TASHKEEL = re.compile(r"[\u064B-\u065F\u0670]")
_NORMALIZATION = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا"})


def normalize_letter(value: str) -> str:
    """Normalize one Arabic cell without accepting multi-character input."""
    value = _TASHKEEL.sub("", value or "").replace("ـ", "").strip()
    value = value.translate(_NORMALIZATION)
    return value


def evaluate_crossword(cells: dict[str, str], puzzle: dict = CROSSWORD_PUZZLE) -> dict:
    """Score fully correct words from a submitted grid; solutions remain server-side."""
    valid_cells = {
        f"{row},{col}"
        for row, line in enumerate(puzzle["grid"])
        for col, letter in enumerate(line)
        if letter is not None
    }
    normalized = {}
    for key, value in cells.items():
        if key not in valid_cells or not isinstance(value, str):
            continue
        letter = normalize_letter(value)
        if len(letter) == 1:
            normalized[key] = letter

    results = {}
    for word_id, word in puzzle["words"].items():
        guess = "".join(
            normalized.get(f"{row},{col}", "")
            for row, col in word["cells"]
        )
        results[word_id] = guess == normalize_letter(word["answer"])
    correct = sum(results.values())
    return {
        "score": correct,
        "total_words": len(puzzle["words"]),
        "correct_words": results,
        "completed": correct == len(puzzle["words"]),
    }
