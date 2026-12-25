"""Reproducible statistical & structural verification suite for Ouroboros Cell.

Zero third-party dependencies. Includes Python's random.Random (MT19937) and
hashlib.sha256 strictly as independent external reference baselines.

Usage:
  python3 benchmark.py             # Fast reproducible verification (~100k outputs)
  python3 benchmark.py --million   # Full 1,000,000-output statistical suite
"""
import gc
import hashlib
import math
import os
import random
import sys
import time
import tracemalloc
from multiprocessing import Pool

import ouroboros_cell as oc
from baselines import v1
from observer import run_instrumented, aligned_snapshots


def mt_baseline(seeds, limit=100):
    rng = random.Random(repr(tuple(seeds)))
    return [rng.randint(1, limit) for _ in range(10)]


def sha_baseline(seeds, limit=100):
    h = hashlib.sha256(repr(tuple(seeds)).encode()).digest()
    out, span, ctr = [], 1 << 64, 0
    bound = span - span % limit
    while len(out) < 10:
        d = hashlib.sha256(h + ctr.to_bytes(4, "little")).digest()
        ctr += 1
        for k in range(0, 32, 8):
            if len(out) == 10:
                break
            v = int.from_bytes(d[k:k + 8], "little")
            if v < bound:
                out.append(1 + v % limit)
    return out


def _uniform_worker(args):
    name, start, end, limit = args
    fn = {"ouroboros": oc.machine, "v1": v1.machine, "mt19937": mt_baseline, "sha256": sha_baseline}[name]
    counts = [0] * limit
    pos_sum, pos_sq = [0] * 10, [0] * 10
    pair_sum = [[0] * 10 for _ in range(10)]
    first0 = prev0 = None
    l_xy = l_x = l_x2 = l_n = 0
    for i in range(start, end):
        out = fn([i, i * 3 + 7, i * 7 - 11, (i ^ 0x5555) + 1, i * 13 + 19], limit=limit)
        for j, v in enumerate(out):
            counts[v - 1] += 1
            pos_sum[j] += v
            pos_sq[j] += v * v
        for a in range(10):
            va = out[a]
            for b in range(a + 1, 10):
                pair_sum[a][b] += va * out[b]
        if first0 is None: first0 = out[0]
        if prev0 is not None:
            l_xy += prev0 * out[0]
            l_x += prev0
            l_x2 += prev0 * prev0
            l_n += 1
        prev0 = out[0]
    return counts, pos_sum, pos_sq, pair_sum, l_xy, first0, prev0


def test_uniformity(name, n_runs, limit=100):
    workers = max(1, min(os.cpu_count() or 1, 4))
    chunk = n_runs // workers
    ranges = [(name, i * chunk, n_runs if i == workers - 1 else (i + 1) * chunk, limit)
              for i in range(workers)]
    t0 = time.perf_counter()
    with Pool(workers) as pool:
        parts = pool.map(_uniform_worker, ranges)
    dt = time.perf_counter() - t0
    counts = [sum(p[0][k] for p in parts) for k in range(limit)]
    pos_sum = [sum(p[1][j] for p in parts) for j in range(10)]
    pos_sq = [sum(p[2][j] for p in parts) for j in range(10)]
    pair_sum = [[sum(p[3][a][b] for p in parts) for b in range(10)] for a in range(10)]
    total = n_runs * 10
    exp = total / limit
    chi2 = sum((c - exp) ** 2 / exp for c in counts)
    z = (chi2 - (limit - 1)) / math.sqrt(2 * (limit - 1))
    max_corr = 0.0
    for a in range(10):
        ma = pos_sum[a] / n_runs
        va = math.sqrt(max(1e-12, pos_sq[a] / n_runs - ma * ma))
        for b in range(a + 1, 10):
            mb = pos_sum[b] / n_runs
            vb = math.sqrt(max(1e-12, pos_sq[b] / n_runs - mb * mb))
            max_corr = max(max_corr, abs((pair_sum[a][b] / n_runs - ma * mb) / (va * vb)))
    # Exact lag-1 Pearson correlation of position 0 in seed-index order.
    l_xy = sum(p[4] for p in parts) + sum(a[6] * b[5] for a, b in zip(parts, parts[1:]))
    l_n = n_runs - 1
    l_x, l_y = pos_sum[0] - parts[-1][6], pos_sum[0] - parts[0][5]
    sx2, sy2 = pos_sq[0] - parts[-1][6]**2, pos_sq[0] - parts[0][5]**2
    den = math.sqrt((l_n * sx2 - l_x*l_x) * (l_n * sy2 - l_y*l_y))
    lag1 = (l_n*l_xy - l_x*l_y) / den if den else 0.0
    print(f"  {name:10s} | {total:9d} outs | {dt:5.2f}s | chi2={chi2:6.2f} (z={z:+5.2f}) | "
          f"bins={min(counts)}/{max(counts)} | max|r|={max_corr:.5f} | lag1={lag1:+.5f}")


def test_avalanche_and_bias(name, fn, n_pairs=1000):
    flips, bit_ones = [], [0] * 64
    for i in range(n_pairs):
        base = [i * 17 + 1, i * 31 + 2, i * 47 + 3, i * 61 + 4, i * 89 + 5]
        pert = list(base)
        pert[i % 5] ^= 1 << (i % 32)
        o1, o2 = fn(base, limit=1 << 64), fn(pert, limit=1 << 64)
        flips.append(sum(((a - 1) ^ (b - 1)).bit_count() for a, b in zip(o1, o2)) / 640.0)
        for a in o1:
            v = a - 1
            for b in range(64):
                if (v >> b) & 1:
                    bit_ones[b] += 1
    mean_av = sum(flips) / len(flips)
    std_av = math.sqrt(sum((x - mean_av) ** 2 for x in flips) / len(flips))
    ratios = [c / (n_pairs * 10) for c in bit_ones]
    # Modulo bias check at limit = 3 * 2^62 (ideal bottom-third = 33.33%)
    big_lim, third, low = 3 << 62, 1 << 62, 0
    for i in range(500):
        low += sum(1 for x in fn([i, i + 1, i + 2, i + 3, i + 4], limit=big_lim) if x <= third)
    print(f"  {name:10s} | flip={mean_av*100:6.3f}% +/- {std_av*100:.2f}% | "
          f"bits=[{min(ratios)*100:.2f}%, {max(ratios)*100:.2f}%] | "
          f"mod-bias bottom-1/3={low/5000*100:.2f}% (ideal 33.33%)")


def test_adversarial_and_resources():
    cases = [
        [0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0], [0] * 10,
        [0, 0, 0, 0, 1], [0, 0, 0, 0, -1],
        [1, 1, 1, 1, 1], [-1, -1, -1, -1, -1],
        [25, 88, 88, 5642, 1949], [1949, 5642, 88, 88, 25],
        [10**100, 0, 0, 0, 0], [10**100 + 1, 0, 0, 0, 0], [-10**100, 0, 0, 0, 0],
    ]
    outs = {tuple(oc.machine(c)) for c in cases}
    assert len(outs) == len(cases), "Collision detected on adversarial inputs!"
    # Determinism check
    assert oc.machine([25, 88, 88, 5642, 1949]) == oc.machine([25, 88, 88, 5642, 1949])
    stress = [tuple(oc.machine([0, 0, 0, 0, k])) for k in range(2000)]
    assert len(set(stress)) == 2000
    print(f"  Counter inputs: {len(set(stress))}/2000 unique | special: {len(outs)}/{len(cases)}")
    for name, fn in (("v1", v1.machine), ("ouroboros", oc.machine), ("mt19937", mt_baseline), ("sha256", sha_baseline)):
        t0 = time.perf_counter()
        for i in range(300):
            fn([i, i + 1, i + 2, i + 3, i + 4])
        dt = time.perf_counter() - t0
        gc.collect()
        tracemalloc.start()
        fn([25, 88, 88, 5642, 1949])
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print(f"  {name:10s} | {dt/300*1000:.3f} ms/run | peak {peak/1024:.2f} KiB")
    print(f"  Core: {os.path.getsize(oc.__file__)} bytes")
    zero = run_instrumented([0]*5, force_zero=True)
    end = zero["snapshots"][-1]
    print(f"  Forced zero (512 ops, before output): {sum(bool(x) for x in end)}/128 nonzero, {sum(x.bit_count() for x in end)/8192:.4%} ones")
    a, b = (run_instrumented([k, 88, 88, 5642, 1949]) for k in (25, 26))
    for t, sa, sb in aligned_snapshots(a, b):
        if t in (0, 32, 64):
            print(f"  Diffusion tick {t}: {sum(x != y for x,y in zip(sa,sb))}/128, {sum((x^y).bit_count() for x,y in zip(sa,sb))/8192:.4%} bits")
    for row in (a,b):
        print(f"  Seed {row['seeds'][0]}: {row['distinct_trees']} opcode trees, {row['distinct_recursive_trees']} recursive, {row['distinct_address_signatures']} address signatures, {row['cascades']} cascades, depths {row['depths']}")
    test_avalanche_and_bias("v2@128", lambda seed, limit: oc.machine(seed, limit, 128), 1000)


def main():
    million = "--million" in sys.argv[1:]
    n_runs = 100_000 if million else 10_000
    print("=" * 84)
    print(f"  Ouroboros Cell v2 · Scientific Verification Suite ({n_runs * 10:,} outputs)")
    print("=" * 84)
    print("\n[1] Uniformity, Inter-Position Correlation & Lag-1 Autocorrelation:")
    for name in ("ouroboros", "v1", "mt19937", "sha256"):
        test_uniformity(name, min(n_runs, 20_000) if name == "v1" else n_runs)
    print("\n[2] Aggregate One-Bit Avalanche, 64-Bit Balance & Large-Limit Modulo Bias:")
    for name, fn in (("ouroboros", oc.machine), ("v1", v1.machine), ("mt19937", mt_baseline), ("sha256", sha_baseline)):
        test_avalanche_and_bias(name, fn)
    print("\n[3] Adversarial Inputs, Determinism & Resource Footprint:")
    test_adversarial_and_resources()
    print("=" * 84)


if __name__ == "__main__":
    main()
