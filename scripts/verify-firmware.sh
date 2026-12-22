#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Verify and hash a Samsung stock firmware ZIP. Works on PC files only;
# it never talks to the phone.
# Usage: verify-firmware.sh FIRMWARE.zip SAMLOADER_BINARY OUTPUT_SHA256_FILE
set -euo pipefail

[ $# -eq 3 ] || { echo "usage: $0 FIRMWARE.zip SAMLOADER OUTPUT" >&2; exit 2; }
zip=$(realpath "$1"); samloader=$(realpath "$2"); out=$(realpath -m "$3")
dir=$(dirname "$zip")/extracted
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT

# Run each PID to completion and fail if any of them failed.
wait_all() { local rc=0 p; for p in "$@"; do wait "$p" || rc=1; done; return $rc; }

echo "[1/3] ZIP CRC test, ZIP SHA-256 and extraction (parallel)"
mkdir -p "$dir"
unzip -tq "$zip" & a=$!
(cd "$(dirname "$zip")" && sha256sum "$(basename "$zip")") > "$work/zip.sha" & b=$!
unzip -nq "$zip" -d "$dir" & c=$!
wait_all $a $b $c || { echo "FAILED: ZIP is damaged" >&2; exit 1; }

echo "[2/3] Samsung MD5 and SHA-256 of each package (parallel)"
pids=(); n=0
cd "$dir"
for f in *.tar.md5; do
  [ -e "$f" ] || { echo "FAILED: no .tar.md5 packages found" >&2; exit 1; }
  n=$((n + 1))
  # samloader prints nothing useful on success, so report its exit status.
  { if "$samloader" verify-md5 "$f" > "$work/$f.err" 2>&1; then echo "MD5 ok      $f"
    else echo "MD5 FAILED  $f"; cat "$work/$f.err"; exit 1; fi; } > "$work/$f.md5log" & pids+=($!)
  sha256sum "$f" > "$work/$f.sha" & pids+=($!)
done
rc=0; wait_all "${pids[@]}" || rc=1
cat "$work"/*.md5log
[ $rc -eq 0 ] || { echo "FAILED: a package did not verify" >&2; exit 1; }

echo "[3/3] Writing $out"
cat "$work/zip.sha" "$work"/*.tar.md5.sha > "$out"
cat "$out"
echo "OK: $n packages verified"
