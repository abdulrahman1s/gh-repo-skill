{
  lib,
  stdenv,
  buildNpmPackage,
  importNpmLock,
}:

let
  # package-lock.json has the programs of Biome and TypeScript for all platforms, of
  # some hundred megabytes. Without an address, those of others are not downloaded.
  inherit (stdenv.hostPlatform) node isMusl;
  libc = if isMusl then "musl" else "glibc";
  runsHere =
    module:
    lib.elem node.platform (module.os or [ node.platform ])
    && lib.elem node.arch (module.cpu or [ node.arch ])
    && lib.elem libc (module.libc or [ libc ]);
  lock = lib.importJSON ../package-lock.json;
  packageLock = lock // {
    packages = lib.mapAttrs (
      _: module:
      if module.optional or false && !runsHere module then removeAttrs module [ "resolved" ] else module
    ) lock.packages;
  };
in
buildNpmPackage {
  pname = "@name@";
  inherit (lib.importJSON ../package.json) version;
  src = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.unions [
      ../package.json
      ../package-lock.json
      ../tsconfig.json
      ../tsconfig.build.json
      ../src
    ];
  };
  # Reads the hashes from package-lock.json, so there is none to update here.
  npmDeps = importNpmLock {
    npmRoot = ../.;
    inherit packageLock;
  };
  inherit (importNpmLock) npmConfigHook;

  doCheck = true;
  checkPhase = ''
    runHook preCheck
    npm test
    runHook postCheck
  '';

  meta = {
    description = "@description@";
    homepage = "https://github.com/@owner@/@name@";
    license = lib.licenses.mit;
    mainProgram = "@name@";
    platforms = lib.platforms.unix;
  };
}
