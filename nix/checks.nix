{
  pkgs,
  home-manager,
  module,
}:
let
  home =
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
          programs = {
            claude-code = {
              enable = true;
              package = null;
            };
            obayemi-claude-rules.enable = true;
          };
        }
      ];
    }).activationPackage;

  python = pkgs.python3.withPackages (ps: [ ps.coverage ]);
  source = pkgs.lib.fileset.toSource {
    root = ../.;
    fileset = pkgs.lib.fileset.intersection (pkgs.lib.fileset.unions [
      ../.claude-plugin
      ../rules
      ../skills
      ../hooks
      ../tests
      ../pyproject.toml
      ../README.org
    ]) (pkgs.lib.fileset.fileFilter (file: !file.hasExt "pyc") ../.);
  };
in
{
  installs-the-plugin = pkgs.runCommand "obayemi-claude-rules-install" { } ''
    plugin=${home}/home-files/.claude/skills/obayemi-rules
    test -f $plugin/.claude-plugin/plugin.json
    head -1 $plugin/hooks/run | grep -q '^#!/nix/store/.*python3'
    touch $out
  '';

  readme-lists-every-rule = pkgs.runCommand "obayemi-claude-rules-readme" { } ''
    for path in ${source}/rules/*.md ${source}/skills/*/; do
      name=$(basename $path .md)
      grep -q "^- =$name= :: " ${source}/README.org || { echo "README.org misses $name"; exit 1; }
    done
    touch $out
  '';

  hooks-tests =
    pkgs.runCommand "obayemi-claude-rules-hooks-tests"
      {
        nativeBuildInputs = [
          python
          pkgs.git
        ];
      }
      ''
        cp -r ${source} src && chmod -R u+w src && cd src
        patchShebangs hooks/run
        export HOME=$TMPDIR PYTHONPATH=hooks PYTHONDONTWRITEBYTECODE=1
        coverage run -m unittest discover -s tests -t .
        coverage report
        touch $out
      '';

  hooks-lint =
    pkgs.runCommand "obayemi-claude-rules-hooks-lint"
      {
        nativeBuildInputs = [
          pkgs.ruff
          pkgs.mypy
        ];
      }
      ''
        cd ${source}
        ruff check --no-cache .
        ruff format --no-cache --check .
        mypy --cache-dir $TMPDIR/mypy
        touch $out
      '';
}
