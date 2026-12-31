# Other ecosystems

Only Rust, TypeScript and Python have templates, because only those are tested. For another one, build it from the
nearest template and prove each part before the first push.

1. Run `new.py` with the nearest template into an empty folder: `rust` for one that compiles to a program for each platform,
   `python` or `typescript` for one that is the same everywhere.
2. **Keep** `.github/workflows/release.yml`, `.github/release/`, `.releaserc.yml`, `.github/dependabot.yml`, `flake.nix` and the jobs
   `nix` and `workflows` of `check.yml`. They do not depend on the language.
3. **Replace** these:

   | File | It has to |
   | --- | --- |
   | `check.yml`, jobs `lint` and `test` | Check the format, lint, and test on each platform, with the versions from the lock file |
   | `.github/scripts/pack.sh` | Leave the files for users in `out/`, each with a `.sha256` next to it |
   | `.github/scripts/set-version.sh` | Write its argument as the version into the files of the project |
   | `build.yml` | Install the tools, run `pack.sh`, and upload `out/` under a name for each platform |
   | `nix/package.nix`, `flake.nix` | Build it, with its tools in the dev shell ([nix.md](nix.md)) |
   | `.releaserc.yml`, `assets` | Name the files that `set-version.sh` changes |
   | `.github/dependabot.yml` | Leave as it is, or add the ecosystem |

4. Run every command of the workflows here, then `actionlint`. Test `set-version.sh` twice, with two versions.

Look up the current official action, its release and its commit; do not write them from memory
(`gh api repos/OWNER/NAME/releases/latest --jq .tag_name`, then `scripts/update-actions.py`).

| | Checks | Files for users |
| --- | --- | --- |
| Go | `gofmt -l`, `go vet`, `staticcheck`, `go test -race` | `CGO_ENABLED=0 go build -trimpath`, one per platform; it compiles for others from one machine, but test on each |
| C, C++ | `clang-format`, `clang-tidy`, `ctest` with sanitizers | An archive per platform, or packages |
| Shell | `shellcheck`, `shfmt -d`, `bats` | An archive |
| Web app | Types, lint, unit tests, and Playwright in Chromium, Firefox and WebKit | The built files; deployment is a job of its own after the release, in a GitHub environment |
| Desktop app (Tauri, Electron, Qt) | The same, and a start of the real app under a virtual screen | What each system expects: AppImage or Flatpak, `.dmg`, `.msi` |
| Library only | Tests with the oldest and newest supported versions | The package for its registry ([releases.md](releases.md#package-registries)) |

These lines are starting points and **not tested by this skill**. Say in your report what you ran and what not.
