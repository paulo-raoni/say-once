import unittest

from api.app import handle


class AppTest(unittest.TestCase):
    def test_known_user(self):
        self.assertEqual(handle("/users/1")["name"], "Ada")

    def test_unknown_path(self):
        self.assertIn("error", handle("/nope"))


if __name__ == "__main__":
    unittest.main()
