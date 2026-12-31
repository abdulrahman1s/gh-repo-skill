{ lib, callPackage }:

callPackage ./libraries.nix { } {
  pname = "@name@";
  inherit ((lib.importTOML ../Cargo.toml).package) version;
  src = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.unions [
      ../Cargo.toml
      ../Cargo.lock
      ../src
    ];
  };
  cargoLock.lockFile = ../Cargo.lock;

  meta = {
    description = "@description@";
    homepage = "https://github.com/@owner@/@name@";
    license = lib.licenses.mit;
    mainProgram = "@name@";
    platforms = lib.platforms.unix;
  };
}
