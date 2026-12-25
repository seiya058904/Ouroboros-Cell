<a id="top"></a>

<h1 align="center">🐍 Ouroboros Cell</h1>

<p align="center"><strong>衔尾元胞 · A tiny machine that rewrites itself.</strong></p>

<p align="center">
  Feed it a handful of integers. Let its numbers rearrange their own instructions.<br>
  Watch ten seemingly random numbers emerge from nothing but arithmetic.
</p>

<p align="center">
  <a href="#try-it">▶ Try It</a> &nbsp;·&nbsp;
  <a href="#no-cheats">🎲 No Cheats</a> &nbsp;·&nbsp;
  <a href="#inside">⚙️ Inside the Machine</a> &nbsp;·&nbsp;
  <a href="#experiments">🔬 Experiments</a> &nbsp;·&nbsp;
  <a href="#chinese">中文介绍</a>
</p>

<p align="center"><sub>PURE PYTHON &nbsp;·&nbsp; ~2 KB SOURCE &nbsp;·&nbsp; 128 CELLS &nbsp;·&nbsp; 8 ARITHMETIC EXPRESSIONS &nbsp;·&nbsp; ZERO DEPENDENCIES</sub></p>

---

> **What if a random-number machine could change the way it calculates while it is calculating?**
>
> Not by asking another random-number generator for help. Not by hiding SHA-256 behind an elaborate interface. Just numbers, a few mathematical operations, and a memory in which the result of one calculation can rewrite the instructions for the next.

Ouroboros Cell is a small recreational computing experiment about self-modification, feedback and emergent complexity. Its name comes from the serpent eating its own tail: the machine consumes its own state to create its next state.

It is not trying to win a cryptography competition. The interesting part is that you can read the entire engine in a single sitting.

<a id="try-it"></a>
## ▶ Five numbers in. Ten numbers out.

No installation beyond Python 3. No packages, accounts or network access.

```bash
python ouroboros_cell.py 25 88 88 5642 1949
```

```text
[76, 71, 18, 41, 21, 95, 39, 22, 57, 47]
```

Change only the first number:

```bash
python ouroboros_cell.py 26 88 88 5642 1949
```

```text
[98, 62, 65, 29, 75, 1, 55, 90, 25, 46]
```

All ten positions change in this example. Nothing was shuffled by an external RNG. The two runs simply followed different internal trajectories.

The first five numbers have a little story: December 25, Mercury's orbital period rounded to 88 Earth days, radium's atomic number 88, Mount Elbrus's elevation of 5,642 metres, and the publication year of Orwell's *Nineteen Eighty-Four*. They are illustrative inputs, not independent sources of entropy.

<a id="no-cheats"></a>
## 🎲 No hidden dice

<table>
<tr><td width="50%" valign="top"><h3>Nothing up its sleeve</h3><p>No SHA, MD5, BLAKE or other hash calls. No <code>random</code>, <code>secrets</code>, NumPy RNG or operating-system entropy. No clock, hidden key or network request.</p></td><td width="50%" valign="top"><h3>Just arithmetic</h3><p>Addition, subtraction, multiplication, XOR, bit rotation, modular indexing and feedback. The core is written in ordinary Python, with no imports needed by the engine.</p></td></tr>
<tr><td valign="top"><h3>Data becomes instruction</h3><p>The same memory supplies operands, operation selectors and addresses. A number written now may control the next operation.</p></td><td valign="top"><h3>Small enough to dissect</h3><p>One source file, about 2 KB. The logical memory contains 128 unsigned 64-bit cells: 1 KiB of cell payload, excluding Python overhead.</p></td></tr>
</table>

There is no genuine randomness hiding in the machine. It is deterministic: identical inputs and settings produce identical outputs. The challenge is to create random-looking behaviour without outsourcing the interesting part.

<a id="inside"></a>
## ⚙️ A machine whose gears are also its numbers

Imagine a tiny room containing 128 numbered boxes. Each box contains an integer. There is a pointer telling the machine which box to visit.

The number in that box tells it where to find another box. The second box helps locate a third. Together, their contents select an arithmetic expression. The result changes the contents of the boxes, determines another box to swap with, and helps choose the next destination.

```mermaid
flowchart TD
    A[Current cell] --> B[Find two other cells]
    B --> C[Select arithmetic expression]
    C --> D[Rewrite participating cells]
    D --> E[Swap cells]
    E --> F[Choose next address]
    F --> A
    D --> G[Final state after the run]
    G --> H[Ten output numbers]
```

The feedback loop is the point. A number can be an operand in one step and part of an instruction selector in another. There is no separate, immutable table of effective instructions to follow.

### Eight expressions, many possible paths

The engine selects among eight expressions using the current cell values. These combine addition, subtraction, multiplication, squaring, XOR and bit rotations. Arithmetic results are reduced to 64 bits.

The interpreter itself is fixed. It does not invent new Python syntax or rewrite its source file. What changes is the effective program: which expression is selected, which cells participate, what is written, and where execution goes next.

The default run performs 2,048 evolution steps plus one step for each byte of the encoded input. Ten distinct cell positions are then sampled from the final shared state and mapped to the requested range. They are not ten separately seeded generators.

### A little arithmetic universe

The cell payload contains 8,192 bits. If every bit could vary independently, there would be 2^8192 possible memory configurations. That is a theoretical storage capacity, not a measured reachable state space, period or security strength.

The beauty is not the size of that number. It is that a very small interpreter can navigate a complicated space without storing a giant catalogue of possible programs.

## 🧭 From rotors to mutable memory

The historical Enigma cipher machine offers a useful analogy. Each keypress advanced its rotor mechanism, changing the substitution used for later letters. The same letter could therefore encrypt differently at different positions.

Ouroboros Cell takes inspiration from that feeling of moving machinery, not from Enigma's encryption design. Its imaginary gears are numbers, and those numbers can influence which other gears move.

Enigma was broken through the pioneering work of Polish cryptanalysts and later the efforts of Alan Turing and other Allied codebreakers. Complexity is fascinating, but complexity alone is not security.

<a id="experiments"></a>
## 🔬 A tiny laboratory for curiosity

Try changing a single input, reversing the input order, feeding five zeros, or increasing the number of evolution steps. See what happens rather than assuming the machine is random.

```python
from ouroboros_cell import machine

seed = [25, 88, 88, 5642, 1949]

print(machine(seed))
print(machine([26, *seed[1:]]))
print(machine(seed[::-1]))
print(machine([0] * 5))
print(machine(seed, limit=1_000_000, rounds=4096))
```

You can even look inside the machine while it evolves:

```python
trace = []
machine(seed, trace=trace)

for i, (before, after) in enumerate(zip(trace, trace[1:]), 1):
    changed = sum(a != b for a, b in zip(before, after))
    print(f"Interval {i}: {changed}/128 cells changed")
```

The optional trace records a memory snapshot every 128 iterations. It lets you inspect how widely changes spread without changing the engine's output.

### What would count as a good experiment?

- **Sensitivity:** compare outputs for inputs differing by one bit or one integer.
- **Distribution:** count output frequencies across many independently chosen inputs.
- **Dependence:** check whether output positions or related inputs exhibit correlations.
- **Black-box prediction:** give someone input/output examples and hold back fresh test cases.
- **Complexity density:** ask whether a simpler interpreter could produce equally interesting behaviour.

The two example outputs above were checked against a separate execution of the integer logic. They illustrate sensitivity, not a proof of statistical quality.

## 📐 Specifications

| Property | Value |
| --- | --- |
| Language | Python 3 |
| Input | 5–10 integers, including negative and large integers |
| Output | Exactly 10 integers |
| Default output range | 1–100 inclusive |
| Configurable range | 1 through 2^64 |
| Logical memory | 128 × 64 bits |
| Arithmetic choices | 8 |
| Default evolution | 2,048 steps plus input encoding length |
| Dependencies | None |
| External entropy | None |
| Reproducibility | Deterministic |

## 📚 A small experiment in a much larger tradition

These works explore related ideas; they are not claims that this implementation reproduces their algorithms.

| Work | What makes it interesting |
| --- | --- |
| [Rule 30 / Random Sequence Generation by Cellular Automata](https://content.wolfram.com/sw-publications/2020/07/random-sequence-generation-cellular-automata.pdf), 1986 | A remarkably simple fixed rule can produce complex patterns. |
| [ISAAC](https://burtleburtle.net/bob/rand/isaac.html), 1996 | Integer state and indirect addressing create intertwined computations. |
| [Self-Programmable Cellular Automata](https://bura.brunel.ac.uk/bitstream/2438/1116/3/Pseudorandom%20number%202004.pdf), 2004 | Cellular states can influence the rules used for subsequent evolution. |
| [Chaos Machine](https://eprint.iacr.org/2016/468), 2016 | A number-processing machine based on coupled ideas from chaotic dynamics. |
| [Computational Life](https://arxiv.org/abs/2406.19108), 2024 | Tiny programs interacting and modifying one another can exhibit emergent behaviour. |

Ouroboros Cell combines state-dependent addressing and operation selection in a shared integer memory, with a deliberately small finite-input interface. No claim of historical priority is made.

## ⚠️ What this machine is not

This is not a cryptographically secure PRNG, an encryption algorithm, or a source of true entropy. Mathematical chaos, long periods and statistical independence have not been established. Modulo mapping can introduce bias. Do not use it for passwords, keys, security tokens or real-money draws.

For ordinary production randomness, established generators are usually the sensible choice. This project exists because sometimes understanding and experimenting with the machinery is more interesting than calling a library function.

<a id="chinese"></a>
## 中文介绍 · 为什么要造这样一台机器？

如果只是想得到随机数，Python 一行代码就够了。但如果不准调用随机数函数，不准调用哈希，不准借助时间、系统噪声或秘密密钥，还能不能造出一台看起来很有随机性的机器？

衔尾元胞就是这样一个小实验。

它只有约 2 KB 的 Python 源码。内部的 128 个整数既可以是数据，也可以参与决定指令和地址。一个数字决定去哪里找另一个数字，找到的数字又决定采用哪种运算，运算结果反过来修改这些数字、交换位置，并决定下一步去哪里。

**前面的计算改变后面的计算，后面的计算又能改写前面访问过的元胞。** 这里的“进化”指内部状态和有效运算路径不断变化，并非生物学意义上的自然选择，也不是源代码自行改写。

输入五到十个整数，等待机器完成一轮演化，再观察最终的十个数字。把其中一个输入加一，重新运行，看看整个结果如何改变。

没有外挂，没有把成熟随机算法藏在机器背后。真正好玩的不是随机数本身，而是这些数字如何通过相互作用，改变产生数字的过程。

<p align="center"><strong>Small rules. Tangled consequences. Endless curiosity.</strong><br><sub>规则可以很小，演化可以很有趣。</sub><br><a href="#top">↑ Back to top</a></p>
