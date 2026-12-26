#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Copyright (c) 2026 Akashic-archives
# Create your own private keys for signing an Android system image.
# Run it once. Without this file and its passphrase you cannot make updates
# that keep the data on the phone, so back it up. Never publish it.
set -euo pipefail
umask 077

out=${1:-$(cd "$(dirname "$0")/.." && pwd)/private/keys/a12-signing.p12}
# The standard Android key names. "releasekey" replaces the public "testkey".
names="releasekey platform shared media networkstack bluetooth sdk_sandbox nfc"

[ ! -e "$out" ] || { echo "$out already exists, nothing changed" >&2; exit 1; }
mkdir -p "$(dirname "$out")"

read -rsp "New passphrase (12 characters or more): " KEYPASS; echo
read -rsp "Same passphrase again: " again; echo
[ "$KEYPASS" = "$again" ] || { echo "they are different, nothing created" >&2; exit 1; }
[ ${#KEYPASS} -ge 12 ] || { echo "too short, nothing created" >&2; exit 1; }
export KEYPASS

# Work on a temporary file, so an interrupted run leaves no half-made keystore.
tmp=$out.new
rm -f "$tmp"
trap 'rm -f "$tmp"' EXIT
for name in $names; do
  echo "creating $name"
  keytool -genkeypair -keystore "$tmp" -storetype PKCS12 -storepass:env KEYPASS \
    -alias "$name" -keyalg RSA -keysize 4096 -sigalg SHA256withRSA \
    -validity 10000 -dname "CN=a12 $name" 2>/dev/null
done
mv "$tmp" "$out"
echo "keys saved in $out"
