{ lib }:
extra:
lib.fileset.intersection (lib.fileset.unions (
  [
    ../.claude-plugin
    ../rules
    ../skills
    ../hooks
    ../workflows
  ]
  ++ extra
)) (lib.fileset.fileFilter (file: !file.hasExt "pyc") ../.)
