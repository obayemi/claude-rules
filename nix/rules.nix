lib:
map (lib.removeSuffix ".md") (
  builtins.filter (lib.hasSuffix ".md") (builtins.attrNames (builtins.readDir ../.))
)
