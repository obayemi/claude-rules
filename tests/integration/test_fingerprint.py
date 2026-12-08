import tempfile
import unittest
from pathlib import Path

from obayemi_hooks.fingerprint import fingerprint
from tests.integration.gitrepo import git, init_repo


class FingerprintTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = init_repo(Path(self.tmp.name))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_is_stable_while_nothing_changes(self) -> None:
        self.assertEqual(fingerprint(self.repo), fingerprint(self.repo))

    def test_changes_with_a_tracked_file(self) -> None:
        before = fingerprint(self.repo)
        (self.repo / "tracked.txt").write_text("two\n")

        self.assertNotEqual(fingerprint(self.repo), before)

    def test_changes_with_a_new_file(self) -> None:
        before = fingerprint(self.repo)
        (self.repo / "new.txt").write_text("new\n")

        self.assertNotEqual(fingerprint(self.repo), before)

    def test_ignores_ignored_files(self) -> None:
        (self.repo / ".gitignore").write_text("build/\n")
        before = fingerprint(self.repo)
        (self.repo / "build").mkdir()
        (self.repo / "build" / "out").write_text("x")

        self.assertEqual(fingerprint(self.repo), before)

    def test_survives_a_commit_of_the_same_content(self) -> None:
        (self.repo / "tracked.txt").write_text("two\n")
        before = fingerprint(self.repo)
        git(self.repo, "commit", "-qam", "two")

        self.assertEqual(fingerprint(self.repo), before)

    def test_leaves_the_index_untouched(self) -> None:
        (self.repo / "new.txt").write_text("new\n")
        fingerprint(self.repo)

        status = (self.repo / ".git" / "index").read_bytes()
        self.assertNotIn(b"new.txt", status)

    def test_is_none_outside_a_repository(self) -> None:
        with tempfile.TemporaryDirectory() as elsewhere:
            self.assertIsNone(fingerprint(Path(elsewhere)))


if __name__ == "__main__":
    unittest.main()
