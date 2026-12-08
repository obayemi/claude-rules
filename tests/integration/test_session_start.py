import unittest
from pathlib import Path

from obayemi_hooks.main import handle

PLUGIN_ROOT = Path(__file__).resolve().parents[2]
STATE = Path("/nonexistent")


class SessionStartTest(unittest.TestCase):
    def test_injects_the_rules_as_additional_context(self) -> None:
        output = handle(
            {"hook_event_name": "SessionStart", "source": "startup"}, PLUGIN_ROOT, STATE
        )

        assert output is not None
        specific = output["hookSpecificOutput"]
        self.assertEqual(specific["hookEventName"], "SessionStart")
        self.assertIn("# Challenge, do not agree by default", specific["additionalContext"])
        self.assertIn("`review-and-refine`", specific["additionalContext"])

    def test_ignores_unknown_events(self) -> None:
        self.assertIsNone(handle({"hook_event_name": "Notification"}, PLUGIN_ROOT, STATE))


if __name__ == "__main__":
    unittest.main()
