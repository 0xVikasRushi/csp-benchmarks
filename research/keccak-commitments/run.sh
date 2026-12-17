#!/usr/bin/env bash
# Fetch pinned sources into a new directory, patch the copies, build, measure, tabulate.
set -euo pipefail
base=$(cd "$(dirname "$0")" && pwd)
dest=${1:?Usage: bash run.sh NEW_OUTPUT_DIRECTORY [--prepare-only]}
mkdir -- "$dest"
cd "$dest"
# The parent repositories keep unrelated artefacts in Git LFS. Skipping them saves several GiB.
export CARGO_HOME="$PWD/cargo" CARGO_NET_GIT_FETCH_WITH_CLI=true PYTHONDONTWRITEBYTECODE=1 GIT_LFS_SKIP_SMUDGE=1
unset RUSTFLAGS CARGO_TARGET_DIR CARGO_PROFILE_RELEASE_OPT_LEVEL
ulimit -s 65520 # the macOS hard limit
cp -R "$base"/{hyper-results,whirl-results,spartan-results,vectors.py,measure.py,tabulate.py,baseline.csv} .
# One commit each, by hash. Submodules are fetched into the parent checkout's empty gitlink directories.
while read -r dir url rev; do
  git init -q "$dir"
  git -C "$dir" fetch -q --depth 1 "$url" "$rev"
  git -C "$dir" checkout -q --detach FETCH_HEAD
done <<'PINS'
csp https://github.com/ethereum/csp-benchmarks 4ec2ff80c27542b5f2220262ddd9576c417539c1
csp-air https://github.com/alxkzmn/csp-benchmarks c8cf422e2cfe6929d9b2d896aeb0b597d36ba41b
circom https://github.com/Client-Side-Proving/circom bb7ae6d406debbfe8afc68305cbd6106fda945bc
spartan-audit https://github.com/ethereum/spartan-whir 14d6da4211eda59e65cfd0af5e2dcd89d523edc3
csp-air/whir-p3 https://github.com/alxkzmn/whir-p3 6fe32d9b97caa6cfb9ce4cc4956afa6d2460fd94
csp-air/hyperplonk/p3-playground https://github.com/alxkzmn/p3-playground fdd8c9489eaa5161d094ad25cfeba0ca7d6f8ba8
csp-air/whirlaway/Whirlaway https://github.com/alxkzmn/Whirlaway 01cb8dfe29db6e33a27b6a306fb0c7d91f13c38e
PINS
git -C spartan-audit apply "$PWD/spartan-results/spartan-trace.patch"
git -C csp-air/hyperplonk/p3-playground apply --check "$PWD/hyper-results/instrument.patch"
for p in build.patch whirl.patch; do git -C csp-air/whirlaway/Whirlaway apply "$PWD/whirl-results/$p"; done
if [[ ${2:-} == --prepare-only ]]; then exit 0; fi
(cd circom; cargo +1.100.1 build --locked --release -p circom)
export SPARTAN_WHIR_CIRCOM="$PWD/circom/target/release/circom"
bash spartan-results/build.sh
bash hyper-results/build.sh "$PWD/csp-air" hyper-build
bash whirl-results/build.sh
python3 measure.py
python3 tabulate.py
