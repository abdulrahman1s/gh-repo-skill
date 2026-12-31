# Nix

Every program gets a flake, in any language: `packages`, `devShells`, `checks` and `formatter` for each Linux and
macOS system that it supports. `nix run github:OWNER/NAME` is then the shortest way to try it.

The templates have `flake.nix` without helpers from others, and the package in `nix/package.nix`, written as in
nixpkgs. Find the builder for other languages in the nixpkgs manual:

| | |
| --- | --- |
| Go | `buildGoModule`; `vendorHash` changes with `go.sum` |
| npm | `buildNpmPackage` with `importNpmLock`, which needs no hash |
| pnpm | `fetchPnpmDeps` and `pnpmConfigHook`; the hash changes with the lock file |
| Python | `buildPythonApplication`; dependencies are named again in `nix/package.nix`, in the versions of nixpkgs |
| C, C++ | `stdenv.mkDerivation` with `cmake` or `meson` and `ninja` in `nativeBuildInputs` |
| Web app | The built files as a package; a server also gets a module |

- Take only the needed files as source (`lib.fileset`), or each change of the README builds it again.
- Read the version from the project's own file, so that the release has one place to change.
- A hash that must change with a lock file breaks the pull requests of Dependabot. Prefer builders without one.
- `nix flake check` builds only for the system it runs on. CI runs it on each.
- A desktop app needs its `.desktop` file, icon and wrapper (`wrapGAppsHook4`, `qt6.wrapQtAppsHook`), or it starts only in the dev shell.

## NixOS module

For a program with a service, a system permission or settings: `new.py --service` adds `nix/module.nix` and
`nix/test.nix`. It is a sample that runs once at boot. Change it to what the program is:

- One that keeps running: `Type = "exec"` (or `"notify"`), `Restart = "on-failure"`. Data goes into `StateDirectory`.
- One for each user, such as something on the desktop: `systemd.user.services` and `graphical-session.target`.
- Settings: `settings` of the type `(pkgs.formats.toml { }).type`, written to a file. An option of its own only for what the module uses.
- Secrets: an option for the *path* of a file, given to the service with `LoadCredential`. Never the value: `/nix/store` is
  readable for everyone.
- Start with all the limits in the sample and take back what it needs. `systemd-analyze security NAME` shows the rest.
- The test starts a virtual machine and should check what a user would notice, not only that the service is running.

The README shows the input, the import and the smallest configuration.
