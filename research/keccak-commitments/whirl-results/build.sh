#!/usr/bin/env bash
# Run from the output directory layout that run.sh creates. Patches are already applied there.
set -eu
cd "$(dirname "$0")"
A=../csp-air
test "$(git --no-pager -C "$A" rev-parse HEAD)" = c8cf422e2cfe6929d9b2d896aeb0b597d36ba41b
test "$(git --no-pager -C "$A/whir-p3" rev-parse HEAD)" = 6fe32d9b97caa6cfb9ce4cc4956afa6d2460fd94
test "$(git --no-pager -C "$A/whirlaway/Whirlaway" rev-parse HEAD)" = 01cb8dfe29db6e33a27b6a306fb0c7d91f13c38e
mkdir -p ../whirl-driver/src
{
  echo 'use rand::{RngCore, SeedableRng, rngs::StdRng}; use sha3::{Digest,Keccak256};'
  sed -n '/^pub fn generate_keccak_input(/,/^}/p' "$A/utils/src/lib.rs"
  sed -e '/^use std::borrow::Cow/d' -e '/^use utils::harness/d' -e '/^pub fn whirlaway_bench_properties/,/^}/d' -e 's/utils::generate_keccak_input/generate_keccak_input/' "$A/whirlaway/src/lib.rs"
} > ../whirl-driver/src/lib.rs
cp Cargo.toml Cargo.lock ../whirl-driver/
cp main.rs ../whirl-driver/src/
cd ../whirl-driver
RUSTFLAGS="-C target-cpu=native" cargo +nightly-2026-03-14 build --locked --release
