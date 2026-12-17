#!/bin/bash
# Usage: build.sh PINNED_CSP_CHECKOUT NEW_WORKSPACE. Builds a two-crate copy; the checkout stays clean.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(realpath "$1")
test "$(git --no-pager -C "$root" rev-parse HEAD)" = c8cf422e2cfe6929d9b2d896aeb0b597d36ba41b
test "$(git --no-pager -C "$root"/hyperplonk/p3-playground rev-parse HEAD)" = fdd8c9489eaa5161d094ad25cfeba0ca7d6f8ba8
test "$(git --no-pager -C "$root"/whir-p3 rev-parse HEAD)" = 6fe32d9b97caa6cfb9ce4cc4956afa6d2460fd94
mkdir -p "$2"
cd "$2"
mkdir -p hyperplonk/src utils/src hyperplonk/p3-playground whir-p3
cp "$here"/Cargo.lock .
# The newline after c\ keeps this valid for both GNU and BSD sed.
sed -e '/^members = /,/^]/c\
members = ["hyperplonk","utils"]' -e '/^\[patch.crates-io\]/,$d' "$root"/Cargo.toml > Cargo.toml
cp -r "$root"/hyperplonk/src/keccak hyperplonk/src/
git --no-pager -C "$root"/hyperplonk/p3-playground archive HEAD | tar -x -C hyperplonk/p3-playground
git --no-pager -C "$root"/whir-p3 archive HEAD | tar -x -C whir-p3
sed '/^\[target/,$d' "$root"/hyperplonk/Cargo.toml >hyperplonk/Cargo.toml
echo 'pub mod keccak;' >hyperplonk/src/lib.rs
cat >utils/Cargo.toml <<'TOML'
[package]
name = "utils"
version = "0.1.0"
edition = "2024"
[dependencies]
rand.workspace = true
sha3.workspace = true
TOML
echo 'use rand::{rngs::StdRng, RngCore, SeedableRng}; use sha3::{Digest, Keccak256};' >utils/src/lib.rs
sed -n '/^pub fn generate_keccak_input(/,/^}/p' "$root"/utils/src/lib.rs >>utils/src/lib.rs
cp "$here"/main.rs hyperplonk/src/
patch -p1 -d hyperplonk/p3-playground <"$here"/instrument.patch
RUSTFLAGS="-C target-cpu=native" cargo +nightly-2026-03-14 build --locked --release -p hyperplonk
