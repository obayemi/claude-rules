pkgs: {
  python = pkgs.python3.withPackages (ps: [ ps.coverage ]);
  linters = [
    pkgs.ruff
    pkgs.mypy
  ];
}
