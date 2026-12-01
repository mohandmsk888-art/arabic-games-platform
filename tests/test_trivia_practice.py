import unittest

from app.services.trivia_practice import create_practice_credentials, verify_practice_token


class TriviaPracticeCredentialTests(unittest.TestCase):
    def test_new_credentials_are_unique(self):
        first = create_practice_credentials()
        second = create_practice_credentials()
        self.assertNotEqual(first[0], second[0])
        self.assertNotEqual(first[1], second[1])

    def test_token_verification_accepts_only_matching_token(self):
        _, token, token_hash = create_practice_credentials()
        self.assertTrue(verify_practice_token(token, token_hash))
        self.assertFalse(verify_practice_token("wrong-token", token_hash))


if __name__ == "__main__":
    unittest.main()
