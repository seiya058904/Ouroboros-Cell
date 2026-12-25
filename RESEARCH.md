# Ouroboros Cell v2 · Research Notes & Reproducible Release Report

Ouroboros Cell is a small deterministic integer mixer, not a security primitive. This report distinguishes mathematical facts, measurements, and conjectures. The v2 release retains the uploaded draft's interpreter, moving decoding lens, recursive calls, ring cascades, and output coupling; it changes input framing and the release sampler intentionally, so draft and v1 output vectors are not compatible.

## 1. What changed from v1 and the v2 draft?

The pinned v1 source is provided in [baselines/v1.py](baselines/v1.py), copied byte-for-byte from commit `4b0b20a435f19505b32e9d467f87b3bb07a655db` (1,930 bytes; Git reports 51 newline characters). v1 selects from eight expressions, evaluates every expression in a tuple, uses a fixed decoding layout and reads ten terminal cells. Its modular squaring is non-injective (the number of preimages varies), and direct modulo mapping can be biased.

v2 keeps 128 unsigned 64-bit cells and adds the mutable lens `g`. The interpreter itself is fixed; the effective opcode, shift, addresses, recursion and feedback vary with the evolving state. It does not modify Python source or create additional entropy.

### 1.1 Input framing: a real draft collision

The draft XORed the sign marker and the first limb into a single cell before the first state update. With `P=PHI` and `M=2^64-1`, the positive input 1 and the negative input `-m`, where

```python
m = ((P ^ ((1 + P) & M) ^ ((2 * P) & M)) - P) & M
```

inject the identical one-limb value in that draft. Direct execution of the uploaded draft confirms that inputs `[1,0,0,0,0]` and `[-11400714819323198484,0,0,0,0]` both return `[24,48,34,40,7,22,72,10,66,27]`. Identical trailing inputs therefore produce identical trajectories. The release injects a header containing the sign and limb count, executes a separate pulse, then absorbs the little-endian 64-bit limbs with one pulse each. This removes that direct algebraic cancellation, not all possible collisions. The number of seeds is still injected before the first header. Arbitrary-precision Python integers are supported (work scales with their limb count).

### 1.2 Four local bijections, not a reversible machine

For fixed `y` and `sh`, operating modulo $2^{64}$:

| Primitive | Forward | Inverse in x |
| --- | --- | --- |
| add | $x+y$ | $z-y$ |
| rxor | $x\oplus\operatorname{rot}(y,sh)$ | same XOR mask |
| omul | $x(y\mathbin{\vert}1)$ | $z(y\mathbin{\vert}1)^{-1}$ |
| r30xor | $x\oplus R_{30}(y)$ | same XOR mask |

Odd multiplication is invertible modulo $2^{64}$ because the multiplier is coprime to the modulus. The Rule 30 update on a 64-bit periodic ring is
`R30(y) = rot(y,1) ^ (y | rot(y,63))`.
For a bit position i its left, center, right inputs are bit i−1, i, i+1 (mod 64). This is the local Boolean rule L XOR (C OR R). **The primitive is x XOR the Rule 30 update of y**, not Rule 30 itself; the map y → R30(y) is not claimed to be bijective.

The four primitives are bijections only in x with other parameters held fixed. State-derived addresses may alias, recursion can overwrite operands, and the lens and cursor change. There is no global inverse or guarantee against degeneracy.

### 1.3 Why an all-zero state wakes up

Start with `s=[0]*128, g=p=0` and bypass input absorption. The first primitive has zero inputs and output, but its write-back includes `g|1`, making `nv=1`; the lens update includes the nonzero constant PHI. Thus the all-zero state is not absorbing. The unit test runs the production source with only initialization/absorption overridden, then compares its final main-evolution ring and output to the instrumented mirror. The observed recovery is reported below; no claim is made about every initial state or future cycle.

### 1.4 Recursive signatures and threshold cascades

An opcode-only signature uses one of four leaf names; a recursive root has a first child signature and either a second child signature or a raw cell read. At depth d the grammar gives $T_0=4$, $T_d=4+4T_{d-1}(T_{d-1}+1)$: 4, 84, 28,564, 3,263,722,644. This excludes addresses, shifts and values and is an upper bound on possible grammar signatures, not reachable trajectories. Actual executions are constrained by decoding bits, state, budget and depth. The observer reports:
- distinct opcode signatures (including nonrecursive primitive leaves);
- distinct recursive opcode signatures (at least one child call);
- distinct partially address-annotated signatures (only right direct-read cell addresses appear).
The counts concern root ticks during the main evolution, not every possible operator or all internal calls. Depth counts are realized maximum call depth per root. The cascade counter counts threshold events across absorption, main evolution, co-evolution and release. No criticality or power-law claim is made.

### 1.5 Rejection release and finite work

Let U = 2^64 and L = limit, with 1 ≤ L ≤ U. Accept v < B = U − (U mod L), and return 1 + v mod L. Each residue has B/L accepted words. For independent uniform 64-bit draws this yields exact uniformity conditional on success, unlike direct modulo (for L=3·2^62 the lowest third receives half the words). Rejected candidates are replaced by fresh engine pulses instead of XORing them into the rejected value. The engine draws are deterministic and may be dependent or nonuniform; no unconditional proof of unbiased output follows.

The first candidate plus at most 128 fresh draws per output are tried. On exhaustion the machine raises RuntimeError rather than hang or apply biased fallback. L=1 and L=2^64 accept every valid word without a redraw. For independent uniform draws the probability of exhausting 129 candidates is at most 2^-129 per slot; this is not a guaranteed bound on this engine. The main-phase primitive budget is exact (512 default, 128 minimum), excluding absorption, 20 output-coupling pulses (at most 4 evaluations each), and release (at most 2,560 evaluations across 10 slots). No external randomness is used.

## 2. Reproduction

```bash
python3 -m unittest -v
python3 benchmark.py
python3 benchmark.py --million
python3 observer.py
python3 observer.py --html observatory.html
```

Python 3.10+; no third-party packages. SHA-256 and MT19937 are external reference functions in benchmark.py, not part of the core. The observer mirrors the engine; output equality and all common 32-tick snapshots are checked against the production implementation. HTML is a standalone static visualization of recorded data. The output trajectories show interim modulo projections, not final rejection-sampled outputs.

Benchmark uniformity uses the ordered seeds `[i,3*i+7,7*i-11,(i^0x5555)+1,13*i+19]`: 100,000 runs per v2/reference engine in full mode, 20,000 for v1 (10 outputs each). The quick mode uses 10,000 runs per engine. The pooled 100-bin Pearson chi-square is descriptive (99 degrees of freedom under independent uniform draws); z is its standardized deviation, not a p-value. Inter-position correlation is the largest absolute Pearson coefficient among the 45 position pairs. Lag-1 is exact Pearson correlation of position 0 between successive input indices including worker boundaries, not concatenated output autocorrelation.

Aggregate one-bit avalanche uses 1,000 pairs, flipping one of the first 32 input bits across five inputs and counting changed bits of the ten raw 64-bit outputs (subtract 1). Mean and population standard deviation are reported across pairs. This is **not** a full strict avalanche criterion matrix. The bit balance is the min/max of 64 bit-position frequencies over 10,000 unperturbed raw words. Large-limit mapping is checked over 500 runs (5,000 outputs) with limit 3·2^62. The ideal independent-uniform bottom-third proportion is 33.33%; finite-sample fluctuations are expected.

Timing is machine-dependent; the benchmark times 300 calls per engine sequentially for single-process latency and measures peak Python allocations with tracemalloc separately. Logical ring storage excludes Python object overhead. The forced-zero and diffusion experiments use the observer; snapshots are aligned on exact shared root ticks, not array index or primitive count. The first input changes from 25 to 26 (+1, two binary bits), and tick 0 is **after** absorption. Counter stress checks for observed full ten-tuple collisions only, not theoretical collision resistance.

## 3. Release measurements

Independent release run, 2026-12-25, CPython 3.12.16, Linux sandbox, four benchmark workers (CPU time and allocation peaks vary by host). Eight regression tests passed; terminal and standalone HTML export ran successfully. The pinned v1 blob hash matches GitHub (`4d840a93eb0d733c202cea8e0bf4d844a5f023eb`).

The full run completed with exit status 0. Its measured data are reproduced here verbatim:

```text
====================================================================================
  Ouroboros Cell v2 · Scientific Verification Suite (1,000,000 outputs)
====================================================================================

[1] Uniformity, Inter-Position Correlation & Lag-1 Autocorrelation:
  ouroboros  |   1000000 outs | 135.57s | chi2= 95.36 (z=-0.26) | bins=9689/10348 | max|r|=0.00706 | lag1=+0.00170
  v1         |    200000 outs | 99.91s | chi2= 93.86 (z=-0.37) | bins=1891/2115 | max|r|=0.01746 | lag1=-0.00616
  mt19937    |   1000000 outs |  1.48s | chi2=114.29 (z=+1.09) | bins=9741/10239 | max|r|=0.00897 | lag1=+0.00208
  sha256     |   1000000 outs |  0.88s | chi2= 93.52 (z=-0.39) | bins=9799/10284 | max|r|=0.00859 | lag1=+0.00570

[2] Aggregate One-Bit Avalanche, 64-Bit Balance & Large-Limit Modulo Bias:
  ouroboros  | flip=49.997% +/- 2.02% | bits=[48.60%, 51.07%] | mod-bias bottom-1/3=33.10% (ideal 33.33%)
  v1         | flip=50.038% +/- 2.04% | bits=[48.91%, 51.28%] | mod-bias bottom-1/3=50.46% (ideal 33.33%)
  mt19937    | flip=49.937% +/- 1.95% | bits=[48.69%, 51.03%] | mod-bias bottom-1/3=33.32% (ideal 33.33%)
  sha256     | flip=50.028% +/- 1.90% | bits=[48.26%, 51.47%] | mod-bias bottom-1/3=33.28% (ideal 33.33%)

[3] Adversarial Inputs, Determinism & Resource Footprint:
  Counter inputs: 2000/2000 unique | special: 12/12
  v1         | 13.414 ms/run | peak 6.47 KiB
  ouroboros  | 2.536 ms/run | peak 7.57 KiB
  mt19937    | 0.021 ms/run | peak 3.40 KiB
  sha256     | 0.010 ms/run | peak 0.74 KiB
  Core: 3563 bytes
  Forced zero (512 ops, before output): 128/128 nonzero, 50.0732% ones
  Diffusion tick 0: 56/128, 21.5576% bits
  Diffusion tick 32: 121/128, 47.3999% bits
  Diffusion tick 64: 128/128, 51.1475% bits
  Seed 25: 59 opcode trees, 55 recursive, 80 address signatures, 67 cascades, depths {0: 278, 1: 71, 2: 8, 3: 4}
  Seed 26: 63 opcode trees, 59 recursive, 94 address signatures, 90 cascades, depths {0: 241, 1: 84, 2: 9, 3: 5}
  v2@128     | flip=50.066% +/- 1.99% | bits=[48.99%, 51.26%] | mod-bias bottom-1/3=33.12% (ideal 33.33%)
====================================================================================
```

Interpretation: the tested v2 input family does not show a conspicuous uniformity or linear correlation anomaly in these summary metrics. The large-range experiment is close to the ideal proportion for independent uniform output, unlike v1's direct modulo, but it does not prove exact uniformity. The v2 default budget is faster than v1's default in this run (roughly 5.3×), with slightly larger Python memory use; the two versions execute different work, and the external native-code baselines are much faster. The observer's 59 and 63 opcode signatures are distinct from the 80 and 94 partially address-annotated signatures. The zero-state test establishes recovery for that particular forced starting state, before output coupling. At the minimum budget, aggregate avalanche remains near 50% on the tested pairs.

## 4. Boundaries and future work

A deterministic, fixed-size state cannot create entropy. The input space is unbounded and the output space finite, so collisions must exist. This project offers no formal mixing, period, ergodicity, global invertibility, Lyapunov, or cryptographic security guarantee. The tests are limited empirical checks on specified input families and cannot establish independence or resistance to adversarial prediction. Do not use it for keys, passwords, tokens, gambling, or security-critical randomness. The most useful future work is broader input-family testing, full bitwise avalanche matrices, and searching for short cycles and structured collisions, while retaining the tiny core.

Related work is listed in the README with links; it is inspiration, not a claim of equivalence, novelty, or inherited security.
