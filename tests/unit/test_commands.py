import unittest

from obayemi_hooks.commands import CommandKind, classify


class ClassifyTest(unittest.TestCase):
    def test_plain_commands_are_other(self) -> None:
        self.assertEqual(classify("ls -la && cat README.org"), CommandKind.OTHER)

    def test_read_only_vcs_commands_are_vcs(self) -> None:
        for command in ["git status", "jj log -r @", "jj st", "git -C repo diff"]:
            with self.subTest(command=command):
                self.assertEqual(classify(command), CommandKind.VCS)

    def test_closing_a_change_is_a_commit(self) -> None:
        commands = [
            "git commit -m 'feat: x'",
            "jj commit -m 'feat: x'",
            "jj new",
            "jj split src",
            "jj -R ../repo commit -m x",
            "git -C repo -c user.name=x commit",
            "/usr/bin/git commit",
        ]
        for command in commands:
            with self.subTest(command=command):
                self.assertEqual(classify(command), CommandKind.COMMIT)

    def test_the_strongest_segment_wins(self) -> None:
        self.assertEqual(classify("cd repo && jj st; jj commit -m x"), CommandKind.COMMIT)
        self.assertEqual(classify("make test | tee log && git diff"), CommandKind.VCS)

    def test_environment_assignments_are_skipped(self) -> None:
        self.assertEqual(classify("GIT_EDITOR=true git commit"), CommandKind.COMMIT)

    def test_mentions_inside_arguments_are_not_commands(self) -> None:
        self.assertEqual(classify("echo 'git commit'"), CommandKind.OTHER)
        self.assertEqual(classify("grep -r jj src"), CommandKind.OTHER)

    def test_an_option_with_value_as_last_argument_leaves_no_subcommand(self) -> None:
        self.assertEqual(classify("git -C"), CommandKind.VCS)

    def test_assignments_alone_or_empty_lines_are_other(self) -> None:
        self.assertEqual(classify("FOO=bar"), CommandKind.OTHER)
        self.assertEqual(classify(""), CommandKind.OTHER)

    def test_unbalanced_quotes_still_classify(self) -> None:
        self.assertEqual(classify("git commit -m 'oops"), CommandKind.COMMIT)


if __name__ == "__main__":
    unittest.main()
