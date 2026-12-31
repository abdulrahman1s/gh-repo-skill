#!/usr/bin/env bash
# pack.sh: put the folder of the skill into out/, with its checksum.
set -euo pipefail
cd "$(dirname "$0")/../.."

rm -rf out
mkdir out
git ls-files -z skills/gh-repo |
  tar --null --files-from=- --transform='s|^skills/||' --sort=name --owner=0 --group=0 --numeric-owner -czf out/gh-repo-skill.tar.gz
tar -tzf out/gh-repo-skill.tar.gz | grep -qx gh-repo/SKILL.md
cd out
sha256sum gh-repo-skill.tar.gz > gh-repo-skill.tar.gz.sha256
