# Ouroboros Cell

**A tiny machine that rewrites itself.**

Ouroboros Cell is an experimental deterministic number generator in a single Python file. Give it five to ten integers; it returns ten numbers. No hashes, no library PRNG, no dependencies.

The fun is inside: 128 unsigned 64-bit cells share a single memory space. A cell can be data, an instruction selector, or an address. Each step reads other cells, chooses one of eight arithmetic expressions, writes back into the participating cells, swaps cells, and jumps to a new location. The changed memory controls the next step.

Like a rotor machine, the effective transformation changes as the machine operates. Unlike Enigma, this is not an encryption device and has no physical rotors.

## Run

```sh
python ouroboros_cell.py 25 88 88 5642 1949
```

Or import `machine` from `ouroboros_cell`. The default output range is 1–100; `limit` and `rounds` are configurable. Identical inputs and settings reproduce identical results. The ten outputs are observations of the final shared state.

## Why?

The experiment is about complexity density: how much interesting behavior can emerge from a tiny interpreter and a mutable memory? The core uses only 1 KiB of logical cell storage (excluding Python overhead).

This is a recreational pseudo-random generator, not a cryptographic primitive. It does not create entropy, its statistical quality is not established, and its modulo output can introduce bias. No claim of novelty or security is made.

## Related ideas

- Stephen Wolfram, [Random Sequence Generation by Cellular Automata](https://content.wolfram.com/sw-publications/2020/07/random-sequence-generation-cellular-automata.pdf).
- Guan and Tan, [Pseudorandom Number Generation With Self-Programmable Cellular Automata](https://bura.brunel.ac.uk/bitstream/2438/1116/3/Pseudorandom%20number%202004.pdf).
- [Computational Life](https://arxiv.org/abs/2406.19108), 2024.
- [Chaos Machine](https://eprint.iacr.org/2016/468), 2016.

## 中文简介

衔尾元胞是一台微型自修改数学机器。数字既是数据，也是选择指令和寻址的材料。每次计算都会改变后续计算的方式。它的目标不是加密，而是用尽可能少的代码创造有趣的复杂行为。
