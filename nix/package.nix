{ lib, stdenvNoCC }:
stdenvNoCC.mkDerivation {
  pname = "obayemi-claude-rules";
  version = "0-unstable";
  src = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.fileFilter (file: file.hasExt "md") ../.;
  };
  installPhase = "cp -r . $out";
  meta = {
    description = "obayemi's claude rules";
  };
}
