#!/usr/bin/env bash
# pack.sh: build the package and put it into out/, with its checksum.
set -euo pipefail
cd "$(dirname "$0")/../.."

rm -rf dist out
mkdir out
npm run build
npm pack --pack-destination out
cd out
for file in *.tgz; do
  sha256sum "$file" > "$file.sha256"
done
