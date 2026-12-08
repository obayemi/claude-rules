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

  tools = import ./tools.nix pkgs;
  source = pkgs.lib.fileset.toSource {
    root = ../.;
    fileset = import ./fileset.nix { inherit (pkgs) lib; } [
      ../tests
      ../pyproject.toml
      ../README.org
      ../biome.json
    ];
  };
in
{
  installs-the-plugin = pkgs.runCommand "obayemi-claude-rules-install" { } ''
    plugin=${home}/home-files/.claude/skills/obayemi-rules
    test -f $plugin/.claude-plugin/plugin.json
    head -1 $plugin/hooks/run | grep -q '^#!/nix/store/.*python3'
    touch $out
  '';

  readme-lists-every-component =
    pkgs.runCommand "obayemi-claude-rules-readme-components" { }
      ''
        for path in ${source}/rules/*.md ${source}/skills/*/ ${source}/workflows/*.js; do
          name=$(basename $(basename $path .md) .js)
          grep -q "^- =$name= :: " ${source}/README.org || { echo "README.org misses $name"; exit 1; }
        done
        touch $out
      '';

  hooks-tests =
    pkgs.runCommand "obayemi-claude-rules-hooks-tests"
      {
        nativeBuildInputs = [
          tools.python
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
        nativeBuildInputs = tools.linters;
      }
      ''
        cd ${source}
        ruff check --no-cache .
        ruff format --no-cache --check .
        mypy --cache-dir $TMPDIR/mypy
        touch $out
      '';

  workflow-tests =
    pkgs.runCommand "obayemi-claude-rules-workflow-tests"
      {
        nativeBuildInputs = [ tools.nodejs ];
      }
      ''
        cd ${source}
        node --test 'tests/**/*.test.mjs'
        touch $out
      '';

  workflow-lint =
    pkgs.runCommand "obayemi-claude-rules-workflow-lint"
      {
        nativeBuildInputs = [ pkgs.biome ];
      }
      ''
        cp -r ${source} src && chmod -R u+w src && cd src
        for script in workflows/*.js; do
          sed -i 's/^return await review();$/await review();/' $script
        done
        biome ci .
        touch $out
      '';
}
