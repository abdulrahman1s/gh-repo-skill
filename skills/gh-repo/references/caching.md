# Caching

**A green first run proves nothing: it only saves.** Run the workflow a second time, and look in its log for a cache that was
found *and* for the step after it to be faster. Then change something small and run again.

| What | How | |
| --- | --- | --- |
| Rust libraries | `Swatinem/rust-cache`, `save-if` on `main` | In the template |
| npm downloads | `cache: npm` of `actions/setup-node` | In the template |
| uv downloads | `enable-cache` of `astral-sh/setup-uv` | In the template |
| Rust libraries in Nix | `nix/libraries.nix` and `.github/actions/nix` | In the Rust template |
| Other Nix packages | Nothing: they come from cache.nixos.org, as fast as from GitHub's cache | |

The CI of this skill runs the samples of the templates twice with the same content: each of these caches was found and used the second
time, on all platforms of the template. The samples have next to no dependencies, so that shows that they work, not what they save.

- Pull requests can read caches of `main`, but not those of each other. So save on `main` only.
- GitHub keeps 10 GB for a repository and drops what was not used for a week. A big cache pushes out the useful ones.
- The key is a hash of what the content is made of: the lock file, the platform and the compiler.
- Do not cache what is faster to make again. Restoring a gigabyte takes about half a minute.
- Only caches of the default branch reach a release. Someone who can write them can change the released program, so
  for a sensitive program build releases without a cache.

## Nix

Nix compiles a Rust package in one step, with all libraries, each time something changes. `nix/libraries.nix` makes them a
derivation of their own, which depends on `Cargo.lock` but not on the code or the version. `.github/actions/nix` keeps only
that result, as a small binary cache in a folder (`nix copy --to file://…`), under its store hash. The same idea works for others
that compile dependencies; [crane](https://crane.dev) does it for Rust workspaces.
Test it by changing one line of the program and building with `--print-build-logs`: no library may be compiled again.

Measured on a second run with a hit in [task-window](https://github.com/abdulrahman1s/task-window), a desktop program with about
37 MB of compiled libraries: its build took 65 instead of 86 seconds on x86 and 49 instead of 94 on ARM, and the check of the
package 75 instead of 110.

**Known trap: do not cache all of `/nix/store`.** `nix-community/cache-nix-action` v7.0.2 after
`DeterminateSystems/nix-installer-action` v23 saved without an error, and then every job that found the cache failed while
restoring it. The caches had 0.8 to 2.7 GB and took 24 to 84 seconds to restore.
