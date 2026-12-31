{ lib, python3Packages }:

python3Packages.buildPythonApplication {
  pname = "@name@";
  inherit ((lib.importTOML ../pyproject.toml).project) version;
  pyproject = true;
  src = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.unions [
      ../pyproject.toml
      ../README.md
      ../LICENSE
      ../src
      ../tests
    ];
  };

  build-system = [ python3Packages.uv-build ];
  # The `dependencies` of pyproject.toml, from nixpkgs.
  dependencies = [ ];
  nativeCheckInputs = [ python3Packages.pytestCheckHook ];

  meta = {
    description = "@description@";
    homepage = "https://github.com/@owner@/@name@";
    license = lib.licenses.mit;
    mainProgram = "@name@";
    platforms = lib.platforms.unix;
  };
}
