{ lib, stdenvNoCC }:
let
  rules = import ./rules.nix lib;
in
stdenvNoCC.mkDerivation {
  pname = "obayemi-claude-rules";
  version = "0-unstable";
  src = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.unions (map (rule: ../${rule}.md) rules);
  };
  installPhase = "cp -r . $out";
  meta = {
    description = "obayemi's claude rules";
  };
}
