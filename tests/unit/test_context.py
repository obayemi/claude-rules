import unittest

from obayemi_hooks.context import CONTEXT_LIMIT, ContextTooLargeError, Rule, build_context


class BuildContextTest(unittest.TestCase):
    def test_joins_rules_in_name_order(self) -> None:
        rules = [Rule("testing", "# Testing\n"), Rule("comments", "# Comments\n")]

        context = build_context(rules)

        self.assertLess(context.index("# Comments"), context.index("# Testing"))

    def test_separates_rules_with_a_blank_line(self) -> None:
        context = build_context([Rule("a", "# A\n"), Rule("b", "# B\n")])

        self.assertIn("# A\n\n# B", context)

    def test_introduces_the_rules_as_always_on(self) -> None:
        context = build_context([Rule("a", "# A\n")])

        self.assertTrue(context.startswith("<obayemi-rules>"))
        self.assertTrue(context.rstrip().endswith("</obayemi-rules>"))

    def test_rejects_rules_over_the_context_limit(self) -> None:
        with self.assertRaises(ContextTooLargeError):
            build_context([Rule("huge", "x" * CONTEXT_LIMIT)])


if __name__ == "__main__":
    unittest.main()
