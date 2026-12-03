{
  config,
  lib,
  pkgs,
  ...
}:
let
  cfg = config.programs.obayemi-claude-rules;
  available = lib.pipe ../. [
    builtins.readDir
    builtins.attrNames
    (builtins.filter (lib.hasSuffix ".md"))
    (map (lib.removeSuffix ".md"))
  ];
in
{
  options.programs.obayemi-claude-rules = {
    enable = lib.mkEnableOption "obayemi's claude rules";

    package = lib.mkOption {
      type = lib.types.package;
      default = pkgs.obayemi-claude-rules or (pkgs.callPackage ./package.nix { });
      defaultText = lib.literalExpression "pkgs.obayemi-claude-rules";
      description = "Package holding the rule files.";
    };

    rules = lib.mkOption {
      type = lib.types.listOf (lib.types.enum available);
      default = available;
      example = [
        "testing"
        "vcs"
      ];
      description = "Rules to install into {file}`~/.claude/rules`.";
    };
  };

  config = lib.mkIf cfg.enable {
    home.file = lib.genAttrs' cfg.rules (
      rule: lib.nameValuePair ".claude/rules/${rule}.md" { source = "${cfg.package}/${rule}.md"; }
    );
  };
}
