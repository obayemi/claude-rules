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
            programs.obayemi-claude-rules = config // {
              enable = true;
            };
          }
        ];
      }).activationPackage
    }/home-files/.claude/rules";

  expectRules =
    name: config: expected:
    let
      dir = rulesDir config;
    in
    pkgs.runCommand "obayemi-claude-rules-${name}" { } ''
      diff <(ls ${dir}) <(printf '%s.md\n' ${toString expected})
      for rule in ${toString expected}; do
        diff ${dir}/$rule.md ${../.}/$rule.md
      done
      touch $out
    '';

  selected = [
    "testing"
    "vcs"
  ];
in
{
  installs-every-rule = expectRules "all" { } [
    "challenge"
    "comments"
    "commit"
    "quality"
    "review-and-refinement"
    "scripts"
    "testing"
    "understanding"
    "vcs"
    "workflows"
    "worktree"
  ];
  installs-selected-rules = expectRules "selected" { rules = selected; } selected;

  readme-lists-every-rule = pkgs.runCommand "obayemi-claude-rules-readme" { } ''
    for rule in ${toString (import ./rules.nix pkgs.lib)}; do
      grep -q "^- =$rule= :: " ${../README.org} || { echo "README.org misses $rule"; exit 1; }
    done
    touch $out
  '';
}
