import unittest
from tools.approve_plan import clean_terminal_input


class TerminalInputTests(unittest.TestCase):
    def test_yes_is_case_insensitive(self):
        self.assertEqual(clean_terminal_input("YES"), "yes")
        self.assertEqual(clean_terminal_input("yEs"), "yes")

    def test_backspace_edits_input(self):
        self.assertEqual(clean_terminal_input("yes\x08\x08"), "y")

    def test_delete_edits_input(self):
        self.assertEqual(clean_terminal_input("yes\x7f\x7f"), "y")

    def test_arrow_escape_is_removed(self):
        self.assertEqual(clean_terminal_input("yes\x1b[D"), "yes")

    def test_invalid_text_is_not_approval(self):
        self.assertEqual(clean_terminal_input("yes please"), "yes please")


if __name__ == "__main__":
    unittest.main()
