import unittest

from app.services.trivia_practice import (
    answer_practice_question,
    create_practice_session,
    finish_practice_session,
    get_practice_session,
)


class TriviaPracticeTests(unittest.TestCase):
    def setUp(self):
        self.questions = [
            {
                "id": 101,
                "correct_option": 2,
                "options": ["أ", "ب", "ج", "د"],
                "explanation": "شرح تجريبي",
            }
        ]
        self.session_id, self.token = create_practice_session(self.questions)

    def test_token_is_required(self):
        self.assertIsNone(get_practice_session(self.session_id, "wrong-token"))
        self.assertIsNotNone(get_practice_session(self.session_id, self.token))

    def test_correct_answer_scores_without_official_points(self):
        session = get_practice_session(self.session_id, self.token)
        result = answer_practice_question(session, 101, 2)
        self.assertTrue(result["correct"])
        self.assertEqual(result["score"], 1)
        self.assertEqual(result["points_awarded"], 0)
        self.assertTrue(result["completed"])

    def test_question_cannot_be_answered_twice(self):
        session = get_practice_session(self.session_id, self.token)
        answer_practice_question(session, 101, 2)
        with self.assertRaises(ValueError):
            answer_practice_question(session, 101, 2)

    def test_finish_never_awards_points(self):
        session = get_practice_session(self.session_id, self.token)
        result = finish_practice_session(session)
        self.assertEqual(result["points_awarded"], 0)
        with self.assertRaises(ValueError):
            answer_practice_question(session, 101, 2)


if __name__ == "__main__":
    unittest.main()
