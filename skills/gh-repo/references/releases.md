# Releases

`.github/workflows/release.yml` runs for each push to `main`:

1. `check` and `build` run in parallel, on all platforms. Nothing gets a version before they pass.
2. `release`: semantic-release reads the commits since the last tag. `fix:` gives a patch, `feat:` a minor and
   `BREAKING CHANGE:` in the message's footer a major version; others, such as `docs:`, `ci:` and `chore:`, give
   none, and the run ends here. It writes the version and the changelog, commits and tags them, and makes a
   **draft** release.
3. `files` builds again from the tag, so that the programs know their version.
4. `summary` is optional, see below.
5. `publish` checks the checksums, adds the files and only then makes the release public. Nobody sees one without
   its files.

The versions of its tools are in `.github/release/`, its settings in `.releaserc.yml`.

## Things to know

- Below 1.0.0, a breaking change gives 1.0.0. If that is too early, call it `feat:` and describe it.
- The commit with the version is pushed by `GITHUB_TOKEN`. That starts no other run, and a rule that protects
  `main` refuses it: allow GitHub Actions to bypass the rule, or leave out `@semantic-release/git` and take the
  version from the tag.
- A `[skip ci]` in a message makes GitHub skip that push. It belongs in the release commit only.

## If a release fails

| Failed | |
| --- | --- |
| `check`, `build` | No version was given out. Fix it and push |
| A job says `not acquired by Runner` | GitHub had no machine free within 15 minutes, which happens with macOS. `gh run rerun <run> --failed` |
| `files`, `publish` | A draft and a tag exist. For a passing problem, `gh run rerun <run> --failed`. Otherwise fix the code as `fix:`, which makes the next version, and delete the draft: `gh release delete v1.2.3` |

## Summary written by AI

The job `summary` can ask a model for one to three sentences for users, which go above the usual list of
changes. The list always stays. **It is off** until the user has set all of these:

```console
$ gh secret set RELEASE_NOTES_API_KEY      # asks for the key; do not put it on the command line
$ gh variable set RELEASE_NOTES_URL --body https://api.anthropic.com/v1/messages
$ gh variable set RELEASE_NOTES_MODEL --body claude-opus-5-6
```

Any provider works that has one of two interfaces, told apart by the end of the address:

| Address ends with | |
| --- | --- |
| `/messages` | Messages API of Anthropic, as above |
| anything else, such as `/v1/chat/completions` | Chat completions, which OpenAI and many others and local servers have |

Look up the current address and model name in the documents of the provider; do not write them from memory.

Tell the user before they turn it on:

- The **commit messages** since the last version go to the provider. That matters for private repositories. Lines
  that name people (`Co-Authored-By:`) are left out, and nothing else is sent: no code or differences.
- It costs a request per release, and the provider's terms on keeping data apply.

What makes it safe, to keep when changing it:

- Without a key, or when the provider fails, is slow (two minutes) or gives an odd answer, there is a warning in the
  log and the release goes on without a summary.
- Only that one step has the key. It runs only for `main` of this repository, never for pull requests, in a job
  that cannot write to the repository.
- Commit messages are written by others and may contain instructions for the model. So its answer is only text: it has no tools,
  it goes through `env:` and a file, never into a command, and one with links or HTML is dropped.
- Agents never see the key: the user types it into `gh secret set`.

This was tested against a local stand-in for both interfaces (`tests/test_release.py` of this skill), not with a real
provider. So look at the first release after turning it on.

## Package registries

Not part of the templates, and **not tested by this skill**. Read the current documents of the registry first.

- Prefer *trusted publishing* (OpenID Connect), which npm, PyPI and crates.io offer: the registry trusts the
  workflow, so there is no secret to keep. The job needs `permissions: id-token: write`.
- Publish in a job of its own after `files`, with the files built there, and before `publish`.
- The TypeScript template has `"private": true` and the Rust one `publish = false`: remove them when the user
  wants that. The names may be taken, and a published version can never be replaced.
