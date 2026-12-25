<a id="top"></a>

<h1 align="center">🐍 Ouroboros Cell</h1>

<p align="center"><strong>衔尾元胞 · A tiny self-modifying recursive chaotic machine.</strong></p>

<p align="center">
  Feed it 5–10 integers. Let its cells interpret each other as recursive programs.<br>
  Watch ten seemingly random numbers co-evolve and emerge from nothing but arithmetic.
</p>

<p align="center">
  <a href="#try-it">▶ Try It</a> &nbsp;·&nbsp;
  <a href="#no-cheats">🎲 No Cheats</a> &nbsp;·&nbsp;
  <a href="#inside">⚙️ Inside v2</a> &nbsp;·&nbsp;
  <a href="#observatory">🔭 Observatory</a> &nbsp;·&nbsp;
  <a href="#benchmarks">📊 Benchmarks</a> &nbsp;·&nbsp;
  <a href="#chinese">中文介绍</a>
</p>

<p align="center"><sub>PURE PYTHON &nbsp;·&nbsp; ~3.5 KB CORE &nbsp;·&nbsp; 128 CELLS &nbsp;·&nbsp; 4 PRIMITIVES → RECURSIVE TREES &nbsp;·&nbsp; ZERO DEPENDENCIES</sub></p>

---

> **What if a miniature machine did not just choose between fixed operations — what if its numbers could invoke each other as sub-programs, shift how instructions are decoded, trigger small-world cascades, and co-evolve their own outputs before releasing them?**
>
> No SHA-256 hidden behind a curtain. No `random`, no `secrets`, no external entropy. Just 128 sixty-four-bit integers, four elementary bijective-in-`x` primitives, and a recursive feedback loop where data, addresses, programs, and the decoding lens all reshape one another.

Ouroboros Cell is a recreational computing and complex-systems experiment about self-modification, recursive composition, and emergent complexity. Its name comes from the serpent eating its own tail: the machine consumes its own evolving state to rewrite how it computes its next state.

It is **not** trying to compete with cryptographic algorithms. Its charm is **complexity density**: you can still read the entire core engine (`ouroboros_cell.py`, 100 lines) in a single sitting, yet its internal behavior spans recursive expression trees, small-world avalanches, and co-evolving outputs.

<a id="try-it"></a>
## ▶ Five numbers in. Ten numbers out.

No installation beyond Python 3.10+. No packages, accounts, or network access.

```bash
python3 ouroboros_cell.py 25 88 88 5642 1949
```

```text
[53, 24, 96, 66, 56, 68, 13, 12, 44, 43]
```

Change only the first number by `+1`:

```bash
python3 ouroboros_cell.py 26 88 88 5642 1949
```

```text
[44, 19, 85, 80, 20, 97, 8, 5, 13, 13]
```

All ten positions differ in this example. Nothing was shuffled by an external RNG — the `+1` perturbation altered the self-modifying absorption, shifted the decoding lens, spawned different recursive expression trees, and sent the machine down an entirely different trajectory.

The default five numbers carry a small story: December 25, Mercury's orbital period (~88 Earth days), radium's atomic number (88), Mount Elbrus's elevation (5,642 m), and the publication year of Orwell's *Nineteen Eighty-Four* (1949). They are illustrative inputs, not independent entropy sources.

<a id="no-cheats"></a>
## 🎲 No hidden dice

<table>
<tr>
  <td width="50%" valign="top"><h3>Nothing up its sleeve</h3><p>No SHA, MD5, BLAKE, or other hash calls. No <code>random</code>, <code>secrets</code>, NumPy RNG, or OS entropy. No system clock, hidden key, or network call.</p></td>
  <td width="50%" valign="top"><h3>Only four primitives</h3><p>Modular addition, state-rotated XOR, odd-multiplier mixing, and XOR with a 64-bit ring <strong>Wolfram Rule 30</strong> update — each is bijective in its first operand when the other parameters are fixed. The full machine is not claimed to be reversible.</p></td>
</tr>
<tr>
  <td valign="top"><h3>Cells call each other</h3><p>Every 64-bit cell is simultaneously data, an address, and a recursive program node decoded through an evolving lens <code>g</code>. Cells invoke other cells up to depth 3, mutating callers and callees alike.</p></td>
  <td valign="top"><h3>Small enough to dissect</h3><p>One core file (3,563 bytes, 100 lines) with 128 × 64-bit cells (1 KiB logical payload). Observation and benchmark tools live in separate files so the core stays minimal.</p></td>
</tr>
</table>

<a id="inside"></a>
## ⚙️ Inside Ouroboros Cell v2

Imagine a ring of 128 numbered boxes, each holding a 64-bit integer, plus a single evolving **decoding lens** `g`.

1. **Mutable Decoding Lens (`g`)**: Before executing cell `i`, the machine views `s[i]` through `u = rot(s[i] ^ g, g)`. Because `g` itself evolves at every step, the exact same 64-bit integer decodes into different opcodes, bit-shifts, operand addresses, and recursion triggers over time.
2. **Recursive Self-Composition (4 Primitives → Implicit Tree Space)**: From `u`, cell `i` chooses one of four bijective-in-`x` primitives — `add`, `rxor` (rotated XOR), `omul` (odd-multiplier mix), or `r30xor` (XOR with a 64-bit ring Rule 30 update: `x ^ rot(y, 1) ^ (y | rot(y, 63))`). When its recursion bit fires under a strict deterministic budget, cell `i` does not just read `s[a]` and `s[b]` — it **executes `a` and `b` as sub-programs** (up to depth 3), forming dynamic composite trees such as `r30xor(add, c107)` without storing any operator table.
3. **Small-World Threshold Cascade**: When the result resonates with the lens (`(z ^ g) & 7 == 0`), the machine triggers a cascade: swapping cell `i` with a distant cell `c` and rippling nonlinear updates into local ring neighbors `c - 1` and `c + 1`. Long-range indirect jumps plus local neighbor toppling spread the illustrated +1 perturbation to all 128 cells by root tick 64 in this run (not a universal guarantee).
4. **Co-Evolving Output Organ & Rejection Mapping**: Instead of passively reading ten cells at the end, ten embryonic outputs interact with their neighbors and inject perturbations back into the 128-cell ring for 20 coupled rounds before release. Range mapping to `1..limit` uses bounded rejection with fresh words. The accepted interval contains each residue equally often; exact uniformity still requires uniform independent candidate words.

```mermaid
flowchart TD
    A[Cell i decoded via evolving lens g] --> B{Recursion bit fires?}
    B -- Yes --> C[Invoke child cells a, b as sub-programs]
    B -- No --> D[Read operands s_a, s_b]
    C --> E[Apply 1 of 4 bijective-in-x primitives]
    D --> E
    E --> F[Rewrite caller, operands & lens g]
    F --> G{Resonance cascade?}
    G -- Yes --> H[Small-world swap + ring neighbor ripple]
    G -- No --> I[Advance pointer under strict budget]
    H --> I
    I --> A
    I --> J[20-round Output Organ Co-Evolution]
    J --> K[Bounded rejection release: 10 integers]
```

### Theoretical space vs. real behavior

The 128 cells hold 8,192 bits ($2^{8192}$ possible ring configurations). The lens and cursor hold additional state. Ignore addresses and parameters, and count ordered opcode signatures: start with four leaf types, then let a parent call its first child and either call its second child or directly read a cell. The grammar gives $T_0=4$ and $T_d=4+4T_{d-1}(1+T_{d-1})$, or **3,263,722,644** signatures at depth ≤3. This is an upper bound for a simplified grammar, not a count of reachable programs. The default run actually observes **59** distinct signatures, including 55 recursive ones (80 when the recorded right-read addresses are retained). These are not period, entropy or security estimates.

The machine does not create new Python instructions or new entropy. Its fixed interpreter keeps recombining the same small rules, with its own changing state selecting what runs next.

<a id="observatory"></a>
## 🔭 Evolution Observatory (Real Telemetry, Zero Fake Animation)

`observer.py` is a standalone, zero-dependency observatory that mirrors the core logic and checks both outputs and sampled states against the core and reveals what happens inside the ring:

```bash
# Terminal observatory (butterfly-effect heatmap + emergent expression trees)
python3 observer.py 25 88 88 5642 1949

# Export a self-contained HTML observatory (no external CDN)
python3 observer.py --html observatory.html 25 88 88 5642 1949
```

You can also inspect snapshots directly from Python using `trace`:

```python
from ouroboros_cell import machine

trace = []
out = machine([25, 88, 88, 5642, 1949], trace=trace)
print("Output:", out)
for i, (before, after) in enumerate(zip(trace, trace[1:]), 1):
    changed = sum(a != b for a, b in zip(before, after))
    print(f"Interval {i}: {changed}/128 cells changed")
```

<a id="benchmarks"></a>
## 📊 Scientific Verification: v1 vs. v2 vs. External Baselines

Run the reproducible test suite yourself (`--million` samples 1,000,000 outputs each from v2, MT19937 and SHA-256, plus 200,000 from v1):

```bash
python3 -m unittest -v
python3 benchmark.py
python3 benchmark.py --million
```

Fresh release measurements, using the same input family for all four engines (v1 samples fewer inputs). No crypto or RNG calls enter the core.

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

Eight independent regression tests also cover exact output vectors, the draft's sign collision, primitive inverses and Rule 30, range boundaries and retry exhaustion, production forced-zero recovery, observer parity, and absence of external dependencies. The forced-zero ring reaches 128/128 nonzero cells (50.07% ones) after the 512-operation main phase.

See [`RESEARCH.md`](RESEARCH.md) for measured results, exact methodology, release regressions, and mathematical analysis.

## 📐 Specifications

| Property | Value |
| --- | --- |
| Language & dependencies | Pure Python 3.10+, zero third-party dependencies |
| Input | 5–10 integers (arbitrary precision, negative and zero supported) |
| Output | On success, exactly 10 integers in `1..limit` (configurable `1..2^64`; explicit error if rejection budget exhausted) |
| Logical memory | 128 × 64-bit cells (1 KiB payload) + 64-bit mutable decoding lens `g` |
| Primitives | 4 bijective-in-`x` ops (`add`, `rxor`, `omul`, `r30xor`) |
| Execution model | Recursive self-composition (depth 0–3) + small-world cascades + 20-round output co-evolution |
| Default compute budget | 512 main-evolution primitive evaluations + input absorption + co-evolution + bounded release |
| Reproducibility | 100% deterministic, zero external entropy |

## 📚 Related Research Tradition

These works inspired the exploration; Ouroboros Cell is an independent miniature experiment and makes no claim of historical priority or equivalence.

| Work | Connection |
| --- | --- |
| [Rule 30 / Random Sequence Generation by Cellular Automata](https://content.wolfram.com/sw-publications/2020/07/random-sequence-generation-cellular-automata.pdf) (Wolfram, 1986) | Simple nonlinear Boolean local rules generate rich bit-level chaos; v2 uses a periodic 64-bit Rule 30 update as an XOR mask. |
| [ISAAC](https://burtleburtle.net/bob/rand/isaac.html) (Jenkins, 1996) | Indirect addressing turns an integer array into a state-dependent routing graph. |
| [Self-Programmable Cellular Automata](https://bura.brunel.ac.uk/bitstream/2438/1116/3/Pseudorandom%20number%202004.pdf) (Guan & Tan, 2004) | Cell states dynamically alter the rules governing future evolution. |
| [Self-Referencing Cellular Automata](https://arxiv.org/abs/1405.4070) (Pavlic, Adams, Davies & Walker, 2014) | Top-down state-dependent rule synthesis explores open-ended trajectories beyond static-rule automata. |
| [Chaos Machine](https://eprint.iacr.org/2016/468) (Czyzewski, 2016) | Coupled chaotic units with push/pull absorption and squeezing dynamics. |
| [Computational Life](https://arxiv.org/abs/2406.19108) (Agüera y Arcas et al., 2024) | Unified code/data tapes spontaneously self-modify — an inspiration for code/data feedback, not evidence of a shared mechanism or property. |

## ⚠️ What This Machine Is Not

These limited statistical experiments (even at 1,000,000 outputs) are **not** cryptographic security. Anyone with the inputs and source can reproduce the output. Ouroboros Cell is **not** a CSPRNG, cipher, or true entropy source. Do not use it for keys, passwords, tokens, gambling, or security-critical protocols. Its purpose is mathematical curiosity, transparent complexity, and hands-on experimentation.

---

<a id="chinese"></a>
## 中文介绍 · 当数字开始互相调用、改写解码器并共同演化

如果只是想要随机数，Python 一行 `random` 就够了。但如果不允许调用任何现成随机数、哈希函数、密码学原语或外部噪声，仅用约 **3.5 KB** 纯 Python 代码，能不能造出一台**内部机制本身就极具数学趣味**的微型自演化机器？

**衔尾元胞（Ouroboros Cell v2）** 正是这样一个实验：

1. **四条基础规则，隐式撑起递归程序空间**：核心只保留 4 个在其他参数固定时对首操作数严格双射的 64 位基础算子（模加、状态旋转异或、奇数乘法、与 64 位环形 Rule 30 更新结果异或）。每个元胞既是数据、地址，也是递归程序节点——它可以把另外两个元胞当作子程序递归调用（最高 3 层深度），在单次运行中凭空涌现出数十种不同的复合表达式树（例如 `r30xor(add, c107)`），而无需保存庞大的算子表。
2. **会进化的“解码透镜” `g`**：同一个 64 位整数在不同时刻含义完全不同——全局透镜 `g` 会随着计算结果不断演化，动态旋转每个元胞的指令位、移位量和寻址位，让“如何解释指令”本身也成为演化的一部分。
3. **小世界阈值级联**：当计算结果与透镜发生共振时，触发远程元胞交换并向环形左右近邻释放雪崩波纹。示例输入首项 +1（25→26，并非单比特翻转）后，主演化第 64 个根步长的差异遍及全部 128 个元胞（51.1% 比特不同）。这只是一次观测，不是普遍保证。
4. **输出器官共演化 + 有界拒绝采样**：最终 10 个数字先与彼此及主环耦合演化 20 轮，再通过拒绝采样释放。接受区间里各个余数拥有相同数量的原像，但严格均匀性仍依赖候选字的分布，不声称已经证明。
5. **从零醒来**：把 128 个元胞与透镜全部强制设为零，首次主演化仍会由奇数增量与固定非零常数注入变化。四个基础算子的局部双射性并不能独立保证抗退化，也不意味着整个系统可逆。

这里的“进化”指状态驱动的规则组合与反馈，并非生物进化、自主生成新代码或真正的随机熵。具体数据见实验报告。v2 与 v1、发布前草稿的输出不兼容；相同版本、相同输入和参数可复现。

欢迎运行 `python3 observer.py` 或 `python3 observer.py --html observatory.html`，亲眼看看一个 `+1` 的微小扰动如何在 128 个数字之间引爆整片混沌。

<p align="center"><strong>Small rules. Recursive consequences. Endless curiosity.</strong><br><sub>规则极简，演化自指，好奇不止。</sub><br><a href="#top">↑ Back to top</a></p>
