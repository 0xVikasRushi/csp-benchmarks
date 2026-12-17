#!/bin/bash
set -eu
cd "$(dirname "$0")"/..
mkdir -p driver/{src,utils/src}
cp spartan-results/Cargo.lock driver/
cp csp/spartan-whir/src/{artifacts,comb_witness}.rs driver/
cp spartan-results/spartan_counts.rs driver/src/main.rs
ln -sfn "$PWD/csp/spartan-whir/circuits" driver/circuits
cat >driver/utils/Cargo.toml <<'EOF'
[package]
name="utils"
version="0.1.0"
edition="2024"
[dependencies]
rand="0.8"
sha3="0.10"
EOF
echo 'use rand::{RngCore,SeedableRng,rngs::StdRng}; use sha3::{Digest,Keccak256};' >driver/utils/src/lib.rs
sed -n '/^pub fn generate_keccak_input(/,/^}/p' csp/utils/src/lib.rs >>driver/utils/src/lib.rs
cat >driver/Cargo.toml <<'EOF'
[package]
name="spartan_counts"
version="0.1.0"
edition="2024"
[dependencies]
utils={path="utils"}
anyhow="1"
sha2="0.10"
hex="0.4"
tempfile="3"
num-bigint="0.4"
num-traits="0.2"
bincode="1.3"
spartan-whir={path="../spartan-audit",features=["parallel"]}
p3-field={git="https://github.com/Client-Side-Proving/Plonky3.git",rev="458ef546a251ab4d9d73c453d24a414334786ca0"}
EOF
cd driver
cargo +nightly-2026-03-14 build --locked --release
