import unittest

from app.services.crossword_practice import CROSSWORD_PUZZLE, evaluate_crossword, normalize_letter


class CrosswordPracticeTests(unittest.TestCase):
    def test_puzzle_has_consistent_crossings(self):
        result = evaluate_crossword({
            "0,0": "ق", "0,1": "م", "0,2": "ر",
            "1,0": "ل", "1,2": "ي",
            "2,0": "م", "2,1": "ل", "2,2": "ح",
        })
        self.assertEqual(result["score"], 4)
        self.assertTrue(result["completed"])

    def test_incorrect_and_missing_letters_do_not_score(self):
        result = evaluate_crossword({"0,0": "ق", "0,1": "ب", "0,2": "ر"})
        self.assertEqual(result["score"], 0)
        self.assertFalse(result["completed"])

    def test_arabic_alef_variants_are_normalized(self):
        self.assertEqual(normalize_letter("أ"), "ا")
        self.assertEqual(normalize_letter("إ"), "ا")

    def test_unknown_cells_are_ignored(self):
        result = evaluate_crossword({"99,99": "ق", "0,0": "ق"})
        self.assertEqual(result["score"], 0)

    def test_puzzle_shape_and_word_count(self):
        self.assertEqual(len(CROSSWORD_PUZZLE["grid"]), 3)
        self.assertEqual(len(CROSSWORD_PUZZLE["words"]), 4)


if __name__ == "__main__":
    unittest.main()
