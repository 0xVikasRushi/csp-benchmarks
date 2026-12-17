# Keccak-256: constraints per committed field element

For the same computation, which SNARK gets the most constraints per field element it commits? This ratio is a first filter for choosing a SNARK, before any WHIR tuning.

**Test.** Three WHIR-based provers over KoalaBear prove Keccak-256 of the same 2,048-byte message (16 permutations): Spartan-WHIR (R1CS, with and without ZK), HyperPlonk (AIR) and Whirlaway (AIR).

**TLDR.** Among the three provers tested, Spartan-WHIR has the highest ratio: 0.72 constraints per committed element, against 0.53 for HyperPlonk and for Whirlaway. For the same hash it commits about 2.1 million field elements, and each AIR prover commits about 4.2 million. Treat the element counts as the firmer result, because R1CS and AIR do not count constraints the same way.

## Results

`C` is constraints. `M` is base-field elements committed, after padding.

| Prover | C | M | C / M | M per permutation | Padding in M |
|---|---:|---:|---:|---:|---:|
| Spartan-WHIR | 1,506,240 | 2,097,152 | 0.718 | 131,072 | 28% |
| Spartan-WHIR, ZK | 1,506,240 | 2,100,842 | 0.717 | 131,303 | 28% |
| Whirlaway | 2,244,612 | 4,194,304 | 0.535 | 262,144 | 51% |
| HyperPlonk | 2,233,989 | 4,194,304 | 0.533 | 262,144 | 51% |

HyperPlonk shows 0.82 if you count before its PCS pads 5,324 columns to 8,192. After padding it equals Whirlaway.

Speed and size are secondary. Each cell is this run on an Apple M4 Pro, then an earlier run on an EPYC 7763. Both used four threads and the median of three proofs.

| Prover | Prove ms | Verify ms | Peak MiB | Proof bytes |
|---|---:|---:|---:|---:|
| Spartan-WHIR | 781 / 4,119 | 109 / 941 | 1,699 / 1,683 | 599,483 / 599,867 |
| Spartan-WHIR, ZK | 4,530 / 65,287 | 159 / 1,459 | 2,635 / 2,984 | 1,680,940 / 1,677,100 |
| Whirlaway | 319 / 1,913 | 10.4 / 33.8 | 309 / 264 | 321,985 / 321,985 |
| HyperPlonk | 341 / 3,033 | 2.5 / 12.4 | 456 / 269 | 519,421 / 520,125 |

Plain Spartan-WHIR's prove time is not stable on this machine. An identical run just before gave 186 ms. The other three moved by less than 10%.

## How it was counted

- **C.** Spartan-WHIR: rows of the compiled R1CS. AIR provers: one per constraint polynomial per active row. There are 384 active rows, 24 rounds × 16 permutations.
- **M.** Length of the polynomials the prover commits, after power-of-two padding. WHIR's internal round oracles are left out for every prover.
- **Extension field.** One quintic-extension element counts as five base elements. Only Spartan-WHIR ZK commits any: 738 mask coefficients, counted as 3,690.
- **Padding.** Spartan-WHIR pads 1,506,208 variables to 2²¹. The AIR provers pad 384 rows to 512, and 5,324 or 5,326 columns to 8,192.

The run checks itself. It fails unless the count models match what each prover reports, Spartan's `C` matches the compiled circuit file, every commitment has the expected size, all provers hash the same message to the same digest, and the counts equal [baseline.csv](baseline.csv).

## Limits

1. **Counting rule.** Counting AIR constraints on all 512 rows, not only the 384 active ones, gives 1.45 and 1.39. That would put both AIR provers ahead.
2. **Different units.** R1CS constraints have degree 2. The AIR ones go up to degree 7, and about 44% of them only zero or copy a cell.
3. **Different statements.** Only the Spartan circuit fixes the message length and padding. Whirlaway also leaves 512 initial capacity bits unconstrained (`keccak_air/src/sponge_air.rs:301`), which lets a prover reach any digest. This was read from the source, not exploited.
4. **Verifier.** Spartan-WHIR runs in `DirectSparse` mode, where the verifier is not succinct. `Spark` mode would commit more.
5. **ZK.** The 3,690 extra elements are mask coefficients only. With their random padding the figure is 49,800, or 2.4% of `M`. ZK proving is several times slower, which `M` does not show.
6. **Security.** Spartan-WHIR uses 115-bit Johnson-bound settings with Poseidon2. The AIR provers use 100-bit capacity-bound settings with Keccak.
7. **Timing.** Do not compare times across provers. Only the AIR provers are built with `target-cpu=native`, and plain Spartan-WHIR's time varied fourfold between runs here.
8. **Scope.** One input size, legacy bit-sponge AIRs, no on-chain verifier. A 128-byte run gives the same order.
9. **Upstream code.** Whirlaway does not compile at its pinned commit. [whirl-results/build.patch](whirl-results/build.patch) fixes that without changing behaviour. HyperPlonk's verifier checks the commitment root only in debug builds (`p3-playground/whir/src/pcs.rs:270`).
10. **Platform.** Run on macOS arm64 only. The earlier run was on Linux x86-64.

**Next.** Complete the two AIR statements, agree on one counting rule, and match the security level and verifier mode. Then tune WHIR.

## Reproduce

Needs git, a C++ compiler, GMP and nlohmann/json headers, rustup, Python 3.10 or newer, about 3 GiB of memory and 2.5 GiB of disk.

```sh
rustup toolchain install nightly-2026-03-14 1.100.1
python3 -m venv /tmp/keccak-venv && . /tmp/keccak-venv/bin/activate
pip install pycryptodome==3.23.0
SIZES=128 bash run.sh /tmp/keccak-smoke   # smoke test, about 2.5 minutes
bash run.sh /tmp/keccak-run               # full run, about 4 minutes
```

The output directory must be new. Results land in `results.csv` and `commitments.csv`, with logs and proofs under `raw/`. In `results.csv`, `M` is the size handed to the PCS and `packed` is the committed size used above. Every source is pinned by commit in [run.sh](run.sh).
