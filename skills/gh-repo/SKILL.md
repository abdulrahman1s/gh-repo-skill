---
name: gh-repo
description: >-
  Create a new GitHub repository, or bring an existing project up to standard, with CI checks and tests,
  automatic versions and releases, caching, a Nix flake, a NixOS module, and builds for Linux, macOS and
  Windows on x86 and ARM. Use when the user asks for a new repo, to put or publish a project on GitHub,
  to set up CI, GitHub Actions, releases, a changelog or AI-written release notes, or to package an app
  for Nix or more platforms.
license: MIT
compatibility: Needs git, gh (signed in), Python 3.12 or newer and internet access. Nix is optional but recommended.
metadata:
  version: "0.1.0"
---

# GitHub repository

The result is a repository where a push to `main` is checked, tested and, if it changes something
for users, released with files for every supported platform. `scripts/new.py` writes the files from
templates that this skill's own CI builds and tests on all platforms; the rest is judgement.

Paths below are relative to the folder of this file.

## 1. Find out what it is

Read the code first; ask only what it cannot answer.

- **Kind**: Rust, TypeScript and Python have templates. Anything else:
  [other-ecosystems.md](references/other-ecosystems.md). Files exist already:
  [existing-projects.md](references/existing-projects.md).
- **Platforms**: Linux on x86 *and* ARM always, macOS and Windows whenever the program can run there.
  Work it out from its code, dependencies and documents as in [platforms.md](references/platforms.md).
  Never claim one that CI does not test.
- **Service or settings on NixOS**: then it also gets a module ([nix.md](references/nix.md)).
- **Public or private**: ask, unless the user said it. Also ask for the license if it is not to be MIT.
- **Owner**: whoever `gh auth status` shows, unless the user names an organization.

## 2. Write the files

```console
$ python3 scripts/new.py --help
$ python3 scripts/new.py rust ~/projects/my-tool --description "One sentence without a full stop" --setup
```

| Option | |
| --- | --- |
| `--platforms linux-x86_64,linux-arm64` | Only those that work. Default: all five |
| `--planned windows-x86_64` | Tried in CI, but may fail without stopping a release |
| `--service` | A NixOS module and a test of it in a virtual machine |
| `--setup` | Also makes the lock files, with the newest versions |

It never changes a file that exists: merge those it lists as `KEPT` by hand. Then replace the sample
program with the real one, and fill in the comments of the README. A README needs a one-line purpose, a
real screenshot (or real output for a command), the shortest way to install it on each platform, and
what is *not* tested. Take the screenshot with sample data, never from the user's own desktop content.

## 3. Check it here

Run the project's own checks (they are in its README, and in `.github/workflows/check.yml`),
`.github/scripts/pack.sh`, `actionlint`, `nix fmt -- --ci` and `nix flake check`. Nix sees only files that Git
knows: `git add --intent-to-add` new ones.

## 4. Publish it

Nothing may leave the computer before the search for private information, which also covers the history.
Fix what it finds, and look at each picture yourself. Commits show the name and address in the
user's Git settings: say which, and offer the noreply address of GitHub if it is not public yet.

```bash
git add LICENSE .gitignore .gitattributes && git commit -m "chore: start the repository"
git tag v0.0.0                       # versions count from here; without it the first would be 1.0.0
git add --all && git status --short  # look at the list
git commit -m "feat: what it does, for the changelog"
python3 <this skill>/scripts/check-private.py .

gh repo create OWNER/NAME --public --description "…"   # or --private
git remote add origin https://github.com/OWNER/NAME.git
git -c credential.helper= -c 'credential.helper=!gh auth git-credential' push --set-upstream origin main v0.0.0
```

The credential helper of `gh` works without a prompt, also where SSH needs a key to be touched.
Creating the repository and the first push need the user's word, which a request for it is.
Add topics with `gh repo edit --add-topic`.

## 5. Watch it

`gh run watch --exit-status` until it is green; read failures with `gh run view --log-failed`, fix the cause and
push again. Then look at the release: every platform has its file and checksum, it is not a draft, and one
downloaded file runs. Run the workflow once more (`gh workflow run release.yml`): caches show only then
whether they work ([caching.md](references/caching.md)).

Tell the user what is tested, what is not, and what only they can do, such as setting secrets.

## Rules for workflows

- Pin actions to a commit, with the version in a comment. `scripts/update-actions.py <project>` moves them to
  the newest releases; Dependabot does it monthly afterwards.
- `permissions: contents: read` at the top; more only for the job that needs it, with a comment why.
- `persist-credentials: false` at each checkout that does not push.
- One matrix job per platform on GitHub's native machines, all in parallel, `fail-fast: false`. No emulation.
- Checks and builds are workflows of their own that the release reuses, so that a release has passed exactly
  what a pull request passes.
- A `timeout-minutes` on every job.
- Text from others (titles, branch names, messages, answers of a model) reaches a shell only through `env:`.

## Secrets

The user sets them: `gh secret set NAME` asks for the value. Never ask for a secret in the chat, and never print it,
write it to a file or commit it. Give it to the one step that uses it, and never to a workflow for pull requests.

Releases can have a summary written by AI. It is off until the user sets a key, works with any provider, and
cannot stop a release: [releases.md](references/releases.md#summary-written-by-ai).

## More

| | |
| --- | --- |
| [releases.md](references/releases.md) | How a release runs, what to do if one fails, the AI summary, package registries |
| [platforms.md](references/platforms.md) | Which platforms, their machines, and pitfalls |
| [caching.md](references/caching.md) | What to cache, what not to, and how to know that it works |
| [nix.md](references/nix.md) | Flakes for any program, and NixOS modules |
| [other-ecosystems.md](references/other-ecosystems.md) | Go, C, web apps, desktop apps and others |
| [existing-projects.md](references/existing-projects.md) | Adding this to a project that has files already |
