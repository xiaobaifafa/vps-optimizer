import unittest
from tools.approve_plan import clean_terminal_input, edit_input_buffer


class TerminalInputTests(unittest.TestCase):
    def test_yes_is_case_insensitive(self):
        self.assertEqual(clean_terminal_input("YES"), "yes")
        self.assertEqual(clean_terminal_input("yEs"), "yes")

    def test_backspace_edits_only_input_buffer(self):
        prompt = "执行此项？输入 yes 才执行 [yes/no]："
        buffer = "nio"
        buffer = edit_input_buffer(buffer, "BACKSPACE")
        buffer = edit_input_buffer(buffer, "BACKSPACE")
        self.assertEqual(buffer, "n")
        self.assertTrue(prompt.endswith("："))
        self.assertNotIn(prompt, buffer)

    def test_delete_edits_only_input_buffer(self):
        buffer = edit_input_buffer("yes", "DELETE")
        self.assertEqual(buffer, "ye")

    def test_ctrl_u_clears_only_input_buffer(self):
        self.assertEqual(edit_input_buffer("mistyped", "CLEAR"), "")

    def test_arrow_escape_is_removed(self):
        self.assertEqual(clean_terminal_input("yes\x1b[D"), "yes")

    def test_embedded_backspace_is_applied(self):
        self.assertEqual(clean_terminal_input("yes\x08\x08"), "y")

    def test_embedded_delete_is_applied(self):
        self.assertEqual(clean_terminal_input("yes\x7f\x7f"), "y")

    def test_invalid_text_is_not_approval(self):
        self.assertEqual(clean_terminal_input("yes please"), "yes please")


if __name__ == "__main__":
    unittest.main()
