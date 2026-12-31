#!/usr/bin/env bash
# pack.sh: build the wheel and the sources into out/, with their checksums.
set -euo pipefail
cd "$(dirname "$0")/../.."

rm -rf out
uv build --out-dir out
rm -f out/.gitignore
cd out
for file in *.whl *.tar.gz; do
  sha256sum "$file" > "$file.sha256"
done
