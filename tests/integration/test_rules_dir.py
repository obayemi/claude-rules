import tempfile
import unittest
from pathlib import Path

from obayemi_hooks.context import build_context, load_rules
from tests.support import PLUGIN_ROOT

REPO_RULES = PLUGIN_ROOT / "rules"


class LoadRulesTest(unittest.TestCase):
    def test_reads_every_markdown_file_by_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "testing.md").write_text("# Testing\n")
            (root / "notes.txt").write_text("ignored")

            rules = load_rules(root)

        self.assertEqual([(rule.name, rule.text) for rule in rules], [("testing", "# Testing\n")])

    def test_shipped_rules_fit_in_the_session_context(self) -> None:
        build_context(load_rules(REPO_RULES))


if __name__ == "__main__":
    unittest.main()
