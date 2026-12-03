{
  pkgs,
  home-manager,
  module,
}:
let
  homeFiles =
    config:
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
    }).activationPackage;

  expectRules =
    name:
    { config, expected }:
    let
      rulesDir = "${homeFiles config}/home-files/.claude/rules";
    in
    pkgs.runCommand "obayemi-claude-rules-${name}" { } ''
      diff <(ls ${rulesDir}) <(printf '%s.md\n' ${toString expected})
      for rule in ${toString expected}; do
        diff ${rulesDir}/$rule.md ${../.}/$rule.md
      done
      touch $out
    '';
in
builtins.mapAttrs expectRules {
  installs-every-rule = {
    config.enable = true;
    expected = [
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
  };

  installs-selected-rules =
    let
      rules = [
        "testing"
        "vcs"
      ];
    in
    {
      config = {
        enable = true;
        inherit rules;
      };
      expected = rules;
    };
}
