{
  lib,
  stdenvNoCC,
  python3,
}:
stdenvNoCC.mkDerivation {
  pname = "obayemi-claude-rules";
  version = "0-unstable";
  src = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.intersection (lib.fileset.unions [
      ../.claude-plugin
      ../rules
      ../skills
      ../hooks
    ]) (lib.fileset.fileFilter (file: !file.hasExt "pyc") ../.);
  };
  buildInputs = [ python3 ];
  installPhase = "cp -r . $out";
  meta = {
    description = "obayemi's claude rules, as a claude code plugin";
  };
}
