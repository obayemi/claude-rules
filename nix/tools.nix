pkgs: {
  python = pkgs.python3.withPackages (ps: [ ps.coverage ]);
  inherit (pkgs) nodejs;
  linters = [
    pkgs.ruff
    pkgs.mypy
    pkgs.biome
  ];
}
