#!/usr/bin/env bash
# pack.sh [target]: build the program and put it into out/, with its checksum.
set -euo pipefail
cd "$(dirname "$0")/../.."

target=${1:-$(rustc --print host-tuple)}
folder=@name@-$target
program=@name@
[[ $target != *windows* ]] || program=@name@.exe

cargo build --release --locked --target "$target"
rm -rf "out/$folder"
mkdir -p "out/$folder"
cp "target/$target/release/$program" LICENSE README.md "out/$folder/"
"out/$folder/$program" --version

cd out
tar -czf "$folder.tar.gz" "$folder"
rm -r "$folder"
# macOS has only the second.
{ sha256sum "$folder.tar.gz" 2>/dev/null || shasum -a 256 "$folder.tar.gz"; } > "$folder.tar.gz.sha256"
