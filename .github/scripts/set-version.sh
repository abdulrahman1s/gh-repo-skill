#!/usr/bin/env bash
# set-version.sh <version>: in the metadata of the skill.
set -euo pipefail
cd "$(dirname "$0")/../.."

version=${1:?which version?}
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.-]+)?$ ]] || { echo "$version is no version" >&2; exit 1; }
sed -i "s/^  version: \".*\"$/  version: \"$version\"/" skills/gh-repo/SKILL.md
grep -q "^  version: \"$version\"$" skills/gh-repo/SKILL.md
