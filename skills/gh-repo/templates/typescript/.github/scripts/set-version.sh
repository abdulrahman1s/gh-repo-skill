#!/usr/bin/env bash
# set-version.sh <version>: in package.json and package-lock.json.
set -euo pipefail
cd "$(dirname "$0")/../.."
npm version "${1:?which version?}" --no-git-tag-version --allow-same-version > /dev/null
