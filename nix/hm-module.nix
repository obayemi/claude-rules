{
  config,
  lib,
  pkgs,
  ...
}:
let
  cfg = config.programs.obayemi-claude-rules;
in
{
  imports = [
    (lib.mkRemovedOptionModule [
      "programs"
      "obayemi-claude-rules"
      "rules"
    ] "Every rule now ships in the obayemi-claude-rules plugin.")
  ];

  options.programs.obayemi-claude-rules = {
    enable = lib.mkEnableOption "obayemi's claude rules plugin";

    package = lib.mkOption {
      type = lib.types.package;
      default = pkgs.obayemi-claude-rules or (pkgs.callPackage ./package.nix { });
      defaultText = lib.literalExpression "pkgs.obayemi-claude-rules";
      description = "Claude Code plugin holding the rules, skills and hooks.";
    };
  };

  config = lib.mkIf cfg.enable {
    assertions = [
      {
        assertion = config.programs.claude-code.enable;
        message = "programs.obayemi-claude-rules installs a plugin through programs.claude-code, enable it.";
      }
    ];

    programs.claude-code.plugins.obayemi-rules = cfg.package;
  };
}
