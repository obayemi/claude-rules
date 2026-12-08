import unittest

from tests.system.plugin import run_hook


class SessionStartHookTest(unittest.TestCase):
    def test_a_new_session_receives_the_rules(self) -> None:
        output = run_hook("SessionStart", {"session_id": "s", "source": "startup"})

        self.assertIn("<obayemi-rules>", output["hookSpecificOutput"]["additionalContext"])


if __name__ == "__main__":
    unittest.main()
