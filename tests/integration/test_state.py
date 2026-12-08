import tempfile
import unittest
from pathlib import Path

from obayemi_hooks.state import SessionState


class SessionStateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.state = SessionState(Path(self.tmp.name) / "session")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_hands_back_a_fingerprint_once(self) -> None:
        self.state.remember_before("toolu_1", "abc")

        self.assertEqual(self.state.take_before("toolu_1"), "abc")
        self.assertIsNone(self.state.take_before("toolu_1"))

    def test_starts_without_changing_commands(self) -> None:
        self.assertEqual(self.state.changing_commands(), frozenset())

    def test_lists_the_commands_marked_as_changing_files(self) -> None:
        self.state.mark_changing("toolu_1")
        self.state.mark_changing("toolu_2")

        self.assertEqual(self.state.changing_commands(), frozenset({"toolu_1", "toolu_2"}))


if __name__ == "__main__":
    unittest.main()
