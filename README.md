# gh-repo

**A skill for AI agents that starts GitHub projects properly: checks, tests, releases, caching and packages, from
the first commit.**

Ask your agent for a repository, and it writes the workflows, tries them on your computer, searches for private
information, publishes the project and watches the first release until it is there. It works with Claude Code, Codex,
and any other agent that supports [Agent Skills](https://agentskills.io).

## Ask for it

> Make a new repo for a Rust command that finds duplicate photos. Public.

> Put this project on GitHub, with CI and releases.

> Set up releases for this repo. It should also run on Windows and ARM.

> Package this for Nix, with a NixOS module for the service.

It asks what the code cannot tell, such as public or private.

## What you get

- **Checks on every pull request**: format, lint, tests, workflows, and the Nix package, all in parallel.
- **Releases by themselves**: a `feat:` or `fix:` on `main` becomes a version with a changelog, once everything has passed. It
  becomes public only when the files for all platforms are attached, with checksums.
- **Linux on x86 and ARM, macOS on both, and Windows**, on real machines, for what your program supports. The README says
  what is tested and what is not.
- **A Nix flake** with package, development shell, checks and formatter, and a NixOS module for services.
- **Caching** of libraries, so that they are not compiled each time.
- **Safe defaults**: actions pinned to commits and kept up to date, few permissions, no secrets in pull requests.
- **A summary written by AI** above the release notes, if you want: off until you set a key, with
  [any provider](skills/gh-repo/references/releases.md#summary-written-by-ai).

| Template | Lint | Test | Files in a release |
| --- | --- | --- | --- |
| Rust | rustfmt, clippy | cargo test | A program for each platform |
| TypeScript | Biome, tsc | node --test | An npm package |
| Python | Ruff | pytest | A wheel and the sources |

For others, such as Go, C++ and web apps, the agent adapts the nearest template and has to test the result itself.

## Install

Needs `git`, [`gh`](https://cli.github.com) (signed in with `gh auth login`) and Python 3.12 or newer. Nix is optional.

### Any agent

With Node.js, the [`skills`](https://github.com/vercel-labs/skills) command finds your agents and installs it for them:

```console
$ npx skills add abdulrahman1s/gh-repo-skill --global
```

Name them with `--agent claude-code --agent codex`. Without `--global` it goes into the current project only.

### Claude Code

```console
$ git clone https://github.com/abdulrahman1s/gh-repo-skill ~/.local/share/gh-repo-skill
$ mkdir -p ~/.claude/skills
$ ln -s ~/.local/share/gh-repo-skill/skills/gh-repo ~/.claude/skills/gh-repo
```

Then ask as above, or type `/gh-repo`.

### Codex

The same, with `~/.agents/skills`:

```console
$ git clone https://github.com/abdulrahman1s/gh-repo-skill ~/.local/share/gh-repo-skill
$ mkdir -p ~/.agents/skills
$ ln -s ~/.local/share/gh-repo-skill/skills/gh-repo ~/.agents/skills/gh-repo
```

Then ask as above, or type `$gh-repo`.

### By hand

Copy the folder [`skills/gh-repo`](skills/gh-repo) to where your agent looks for skills. Each
[release](https://github.com/abdulrahman1s/gh-repo-skill/releases/latest) has it as an archive. An agent without skills can be
told to read its `SKILL.md`.

## Update and remove

| Installed with | Update | Remove |
| --- | --- | --- |
| `npx skills` | `npx skills update gh-repo --global` | `npx skills remove gh-repo --global` |
| `git clone` | `git -C ~/.local/share/gh-repo-skill pull` | Delete the link and the folder |

Your projects do not depend on the skill: they keep working without it.

## Use the parts without an agent

```console
$ python3 skills/gh-repo/scripts/new.py rust my-tool --description "Finds duplicate photos" --setup
$ python3 skills/gh-repo/scripts/check-private.py my-tool
$ python3 skills/gh-repo/scripts/update-actions.py my-tool
```

## What is tested

[CI](.github/workflows/check.yml) makes a project from each template on all five platforms, checks and packs it, and builds
its flake on Linux (x86, ARM) and macOS (ARM). The NixOS module runs in a virtual machine on x86. This repository releases
itself with the workflow of the templates. Every week it all runs again with the newest versions.

Not tested: package registries, web app deployment, private repositories, and the AI summary with a real provider (it is tested with a
stand-in). nixpkgs no longer supports macOS on Intel, so projects have no flake there.

## Development

```console
$ uv run tests/validate.py                     # the skill's format, links and pins
$ python3 tests/test_release.py
$ python3 tests/generate.py rust               # or typescript, python; also --nix and --workflows
$ python3 skills/gh-repo/scripts/update-actions.py .
```

## License

[MIT](LICENSE)
