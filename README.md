<a id="top"></a>

# Ouroboros Cell

**衔尾元胞 · A 3.5 KB self-modifying recursive chaotic machine in pure Python.**

Feed it 5–10 integers. Let 128 cells interpret each other as recursive programs through a shifting decoding lens. Watch ten numbers co-evolve out of nothing but arithmetic—no `random`, no `secrets`, no hashes, no dependencies.

[Try it](#try-it) · [No hidden dice](#no-cheats) · [Inside v2](#inside) · [Observatory](#observatory) · [Benchmarks](#benchmarks) · [中文介绍](#chinese)

---

It is **not** trying to compete with cryptographic algorithms. The point is complexity density: you can read the entire core (`ouroboros_cell.py`, 100 lines, 3,563 bytes) in one sitting while its state spans recursive expression trees, small-world cascades, and co-evolving outputs.

<a id="try-it"></a>
## Five numbers in. Ten numbers out.

Requires Python 3.10+ with zero packages, accounts, or network access.

```bash
python3 ouroboros_cell.py 25 88 88 5642 1949
# [53, 24, 96, 66, 56, 68, 13, 12, 44, 43]

python3 ouroboros_cell.py 26 88 88 5642 1949
# [44, 19, 85, 80, 20, 97, 8, 5, 13, 13]
```

Changing only the first input by `+1` alters all ten positions in this example—reshaping absorption, shifting the decoding lens, and spawning different recursive expression trees. The default numbers encode December 25, Mercury's orbit (~88 days), radium's atomic number (88), Mount Elbrus (5,642 m), and Orwell's *1984* (1949); they are illustrative inputs, not independent entropy.

<a id="no-cheats"></a>
## Design constraints

- **No hidden dice.** Zero SHA/MD5/BLAKE calls, zero `random`/`secrets`/NumPy/OS entropy, no clock, hidden key, or network call.
- **Four primitives only.** Modular addition (`add`), state-rotated XOR (`rxor`), odd-multiplier mixing (`omul`), and XOR with a 64-bit ring Wolfram Rule 30 update (`r30xor`)—each bijective in its first operand when other parameters are fixed (the full machine is not claimed reversible).
- **Cells invoke cells.** Every 64-bit cell acts as data, address, and recursive node decoded through an evolving lens `g`, calling other cells up to depth 3 while mutating callers and callees.
- **Minimal core.** 128 × 64-bit cells (1 KiB logical payload) in 100 lines; observation and benchmark tools stay separate.

<a id="inside"></a>
## Inside v2

1. **Mutable decoding lens (`g`).** Each step inspects `s[i]` through `u = rot(s[i] ^ g, g)`, so the same integer decodes into different opcodes, shifts, addresses, and recursion bits over time.
2. **Recursive self-composition.** When recursion fires under a deterministic budget, cell `i` executes `a` and `b` as sub-programs (depth ≤ 3), producing composite trees such as `r30xor(add, c107)` with no operator table.
3. **Small-world threshold cascade.** Whenever `(z ^ g) & 7 == 0`, the machine swaps cell `i` with a distant cell `c` and ripples nonlinear updates into neighbors `c - 1` and `c + 1`. In the default `+1` run, perturbation reaches all 128 cells by root tick 64 (not a universal guarantee).
4. **Co-evolving output organ & rejection mapping.** Ten embryonic outputs interact with neighbors and inject perturbations back into the ring for 20 rounds before bounded rejection maps words into `1..limit` (equal preimages in the accepted range; exact uniformity still depends on candidate word distribution).

```mermaid
flowchart TD
    A["Cell i decoded via evolving lens g"] --> B{"Recursion bit fires?"}
    B -- Yes --> C["Invoke child cells a, b as sub-programs"]
    B -- No --> D["Read operands s_a, s_b"]
    C --> E["Apply 1 of 4 bijective-in-x primitives"]
    D --> E
    E --> F["Rewrite caller, operands & lens g"]
    F --> G{"Resonance cascade?"}
    G -- Yes --> H["Small-world swap + ring neighbor ripple"]
    G -- No --> I["Advance pointer under strict budget"]
    H --> I
    I --> A
    I --> J["20-round Output Organ Co-Evolution"]
    J --> K["Bounded rejection release: 10 integers"]
```

Under a simplified ordered opcode grammar ($T_0=4$, $T_d=4+4T_{d-1}(1+T_{d-1})$), depth ≤ 3 has an upper bound of **3,263,722,644** signatures (not reachable-program count, period, or entropy). The default run observes **59** distinct signatures, including 55 recursive ones (80 retaining right-read addresses).

<a id="observatory"></a>
## Evolution observatory

`observer.py` mirrors the core, cross-checks outputs and sampled states against it, and visualizes the ring without fake animation:

```bash
python3 observer.py 25 88 88 5642 1949
python3 observer.py --html observatory.html 25 88 88 5642 1949   # standalone, no CDN
```

```python
from ouroboros_cell import machine

trace = []
out = machine([25, 88, 88, 5642, 1949], trace=trace)
print("Output:", out)
for i, (before, after) in enumerate(zip(trace, trace[1:]), 1):
    print(f"Interval {i}: {sum(a != b for a, b in zip(before, after))}/128 cells changed")
```

<a id="benchmarks"></a>
## Verification: v1 vs. v2 vs. baselines

```bash
python3 -m unittest -v
python3 benchmark.py
python3 benchmark.py --million
```

| Metric | v1 | **v2** | MT19937 | SHA-256 |
| --- | ---: | ---: | ---: | ---: |
| Uniformity sample | 200,000 | **1,000,000** | 1,000,000 | 1,000,000 |
| Pearson χ² (99 df) | 93.86 | **95.36** | 114.29 | 93.52 |
| Max absolute position correlation | 0.01746 | **0.00706** | 0.00897 | 0.00859 |
| Lag-1 (first position across input index) | -0.00616 | **+0.00170** | +0.00208 | +0.00570 |
| Mean one-bit avalanche | 50.038% | **49.997%** | 49.937% | 50.028% |
| Large-limit bottom third (ideal 33.33%) | 50.46% | **33.10%** | 33.32% | 33.28% |
| Single-process latency (local measurement) | 13.414 ms | **2.536 ms** | 0.021 ms | 0.010 ms |
| Peak Python allocations | 6.47 KiB | **7.57 KiB** | 3.40 KiB | 0.74 KiB |

Eight regression tests cover exact output vectors, sign collision, primitive inverses and Rule 30, range bounds and retry exhaustion, forced-zero recovery (128/128 nonzero cells, 50.07% ones after 512 main ops), observer parity, and zero external dependencies. See [`RESEARCH.md`](RESEARCH.md) for methodology and mathematical analysis.

## Specifications

| Property | Value |
| --- | :--- |
| Runtime | Pure Python 3.10+, zero third-party dependencies |
| Input | 5–10 arbitrary-precision integers (zero and negative supported) |
| Output | Exactly 10 integers in `1..limit` (`1..2^64`; explicit error if rejection budget exhausted) |
| State | 128 × 64-bit cells (1 KiB) + 64-bit mutable decoding lens `g` |
| Primitives | `add`, `rxor`, `omul`, `r30xor` (bijective in first operand) |
| Compute budget | 512 main evaluations + absorption + 20-round co-evolution + bounded release |
| Reproducibility | 100% deterministic, zero external entropy |

## Related research tradition

| Work | Connection |
| --- | :--- |
| [Rule 30 / CA Randomness](https://content.wolfram.com/sw-publications/2020/07/random-sequence-generation-cellular-automata.pdf) (Wolfram, 1986) | Simple nonlinear local rules yielding chaos; v2 XORs a periodic 64-bit Rule 30 update |
| [ISAAC](https://burtleburtle.net/bob/rand/isaac.html) (Jenkins, 1996) | Indirect addressing turns state arrays into routing graphs |
| [Self-Programmable CA](https://bura.brunel.ac.uk/bitstream/2438/1116/3/Pseudorandom%20number%202004.pdf) (Guan & Tan, 2004) | Cell states alter future evolution rules |
| [Self-Referencing CA](https://arxiv.org/abs/1405.4070) (Pavlic et al., 2014) | State-dependent rule synthesis beyond static automata |
| [Chaos Machine](https://eprint.iacr.org/2016/468) (Czyzewski, 2016) | Coupled chaotic units with absorption and squeezing |
| [Computational Life](https://arxiv.org/abs/2406.19108) (Agüera y Arcas et al., 2024) | Inspiration for code/data feedback (not a shared mechanism claim) |

> [!WARNING]
> **Not cryptographic.** Anyone with the inputs and source can reproduce the output. Do not use Ouroboros Cell for keys, passwords, tokens, gambling, or security-critical systems.

---

<a id="chinese"></a>
## 中文介绍 · 衔尾元胞 v2

在不调用任何随机数、哈希函数、密码学原语或外部噪声的前提下，仅用约 **3.5 KB** 纯 Python 代码（100 行）构建一台自指演化微型机器：

1. **四条基础算子，隐式递归树空间**：模加、状态旋转异或、奇数乘法、与 64 位环形 Rule 30 更新异或（在其他参数固定时对首操作数双射）。元胞可把另外两个元胞当作子程序递归调用（最高 3 层），单次运行涌现数十种复合表达式树。
2. **会进化的解码透镜 `g`**：全局透镜随结果演化，动态改写指令位、移位量和寻址位。
3. **小世界阈值级联**：共振时交换远程元胞并扰动环形近邻；示例输入首项 `+1`（25→26）在主演化第 64 个根步长后波及全部 128 个元胞（51.1% 比特不同，属单次观测）。
4. **输出器官共演化 + 有界拒绝采样**：10 个输出先与彼此及主环耦合 20 轮，再经拒绝采样释放。
5. **从零醒来**：128 个元胞与透镜全部强制置零后仍由奇数增量与常数注入变化（局部双射不单独保证抗退化，也不代表整体可逆）。

v2 与 v1 及草稿输出不兼容；同版本同输入完全可复现。运行 `python3 observer.py` 或 `python3 observer.py --html observatory.html` 可观察完整演化。

<sub>Small rules. Recursive consequences. Endless curiosity. · <a href="#top">Back to top</a></sub>
