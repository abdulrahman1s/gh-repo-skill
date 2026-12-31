# Platforms

| `new.py` | Machine of GitHub | Rust target | Nix system |
| --- | --- | --- | --- |
| `linux-x86_64` | `ubuntu-latest` | `x86_64-unknown-linux-musl` | `x86_64-linux` |
| `linux-arm64` | `ubuntu-24.04-arm` | `aarch64-unknown-linux-musl` | `aarch64-linux` |
| `macos-arm64` | `macos-latest` | `aarch64-apple-darwin` | `aarch64-darwin` |
| `macos-x86_64` | `macos-15-intel` | `x86_64-apple-darwin` | none: nixpkgs dropped it in 26.11 |
| `windows-x86_64` | `windows-latest` | `x86_64-pc-windows-msvc` | none |

They are free for public repositories. Private ones pay with their minutes, macOS and Windows several times as much, so ask
before adding those. Whether a plan has the ARM machine for private repositories: look it up.

## Which ones

Work it out before asking:

1. Documents and issues: does the user promise or plan one?
2. Code that ties it to a system: `/proc`, `/sys`, `ioctl`, systemd, D-Bus, Wayland, X11 (Linux); Cocoa, `launchd` (macOS);
   the registry, `win32` (Windows); `fork`, signals, Unix sockets, `/tmp`, `/etc` (not Windows). Look for `cfg(target_os)`, `process.platform`,
   `sys.platform` and build tags.
3. Dependencies: do the libraries support it, and are there prebuilt ones for ARM?

| Result | |
| --- | --- |
| Works, or only needs small changes | `--platforms`: tested, built and released |
| The user plans it, but it does not work yet | `--planned`: a job that may fail. No file in a release until it passes, and the README says *planned* |
| Tied to one system by what it does | Leave it out, and say so in one sentence of the README |
| Unclear | Ask |

ARM is the rule on Linux, not an extra: code without assembly or prebuilt programs nearly always works.

## Honest README

Only what CI runs is *tested*. Built but not tested, tested without a screen, sound or GPU, or with a service only on x86: say so.
GitHub's ARM machines have no `/dev/kvm`, so the virtual machine that tests a NixOS module runs on x86 only.

## Pitfalls

- **Windows**: Git changes line ends unless `.gitattributes` says `eol=lf`. `run:` uses PowerShell unless a step has `shell: bash`.
  Programs end in `.exe`.
- **macOS**: no `sha256sum` on older ones (`shasum -a 256`), and BSD versions of `sed`, `tar` and `date`. Bash is 3.2. Downloaded
  programs without a signature are stopped by Gatekeeper; signing needs the user's paid Apple account, so say how to open it.
- **Linux**: a program linked against glibc needs one at least as new as the machine that built it. musl avoids that for Rust and Go. With C
  libraries, build on the oldest machine that GitHub offers.
- Python wheels and npm packages without compiled parts are the same for all platforms: build once, test everywhere.
