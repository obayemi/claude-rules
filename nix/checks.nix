{
  pkgs,
  home-manager,
  module,
}:
let
  rulesDir =
    config:
    "${
      (home-manager.lib.homeManagerConfiguration {
        inherit pkgs;
        modules = [
          module
          {
            home = {
              username = "test";
              homeDirectory = "/home/test";
              stateVersion = "25.11";
            };
            programs.obayemi-claude-rules = config;
          }
        ];
      }).activationPackage
    }/home-files/.claude/rules";

  expectRules =
    name: config: expected:
    pkgs.runCommand "obayemi-claude-rules-${name}" { } ''
      diff <(ls ${rulesDir config}) <(printf '%s\n' ${toString expected})
      for rule in ${toString expected}; do
        diff ${rulesDir config}/$rule ${../.}/$rule
      done
      touch $out
    '';
in
{
  installs-every-rule = expectRules "all" { enable = true; } [
    "challenge.md"
    "comments.md"
    "commit.md"
    "quality.md"
    "review-and-refinement.md"
    "scripts.md"
    "testing.md"
    "understanding.md"
    "vcs.md"
    "workflows.md"
    "worktree.md"
  ];

  installs-selected-rules =
    expectRules "selected"
      {
        enable = true;
        rules = [
          "testing"
          "vcs"
        ];
      }
      [
        "testing.md"
        "vcs.md"
      ];
}
