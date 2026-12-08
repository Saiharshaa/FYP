#!/usr/bin/env bash
# Fetch the pinned NemoIR compiler (v0.1.10, macOS aarch64) into nemoir/bin and verify it.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p nemoir/bin && cd nemoir/bin
TAG=v0.1.10; F=nemo-macos-aarch64.tar.gz
curl -fsSL -o "$F" "https://github.com/hkalexling/nemoir/releases/download/$TAG/$F"
curl -fsSL -o SHA256SUMS "https://github.com/hkalexling/nemoir/releases/download/$TAG/SHA256SUMS"
grep " $F\$" SHA256SUMS | shasum -a 256 -c -
tar -xzf "$F" && ./nemo check ../workflows/direct_verdict.nemo
