# Existing projects

`new.py` writes only files that are missing and lists the others as `KEPT`, so it can run in the project's folder. Work on a
branch, and commit or put away the user's own changes first. Give it the name with `--name` if the folder has another.

1. Look first at what is there: workflows, tags, the way versions are given out, protected branches, other release tools. Keep what works. Replace
   it only if the user wants that.
2. Remove the sample program and its test that `new.py` added next to the real code.
3. For each `KEPT` file, compare it with the one in `templates/` and take over what is missing.
4. Versions go on from the newest tag that looks like `v1.2.3`. Tags of another form: set `tagFormat` in `.releaserc.yml`, and
   the `v*` in `release.yml` and `summarize-release.py`. No tags: tag the commit of the last version that users have, or `v0.0.0`.
5. Old commits without `feat:` or `fix:` give no release. That is right: the next one starts it.
6. Search the whole history before a private repository becomes public (`scripts/check-private.py`). A secret that was ever
   pushed counts as known: the user has to replace it, as removing it from the history is not enough. Rewriting the history needs their word.
7. Try the workflows in a pull request, which runs `check` and `build`, before anything reaches `main`.
