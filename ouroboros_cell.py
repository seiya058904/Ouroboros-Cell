"""Ouroboros Cell: self-modifying recursive chaotic integer machine."""
M, N, PHI = (1 << 64) - 1, 128, 0x9E3779B97F4A7C15


def rot(x, n):
    return ((x << (n & 63)) | (x >> (-n & 63))) & M


def _release(v, limit, draw):
    bound = (1 << 64) - (1 << 64) % limit
    for _ in range(128):
        if v < bound: break
        v = draw()
    if v >= bound:
        raise RuntimeError('Rejection budget exhausted')
    return 1 + v % limit


def machine(seeds, limit=100, rounds=512, trace=None):
    seeds = tuple(seeds)
    if not 5 <= len(seeds) <= 10 or not all(type(x) is int for x in seeds):
        raise ValueError('Expected 5-10 integers')
    if type(limit) is not int or type(rounds) is not int or not 1 <= limit <= 1 << 64 or rounds < 128:
        raise ValueError('Invalid limit or rounds')

    # Every cell is data, address, and a recursive program decoded via lens g.
    s = [((i + 1) ** 3 * PHI) & M for i in range(N)]
    p, g, bud = 0, PHI, 0

    def step(i, d):
        nonlocal g, bud
        bud -= 1
        w = s[i]
        u = rot(w ^ g, g)  # Mutable lens g shifts op, shift & addresses.
        op, sh = u & 3, (u >> 2) & 63
        a = (i + 1 + (u >> 8) % 127) & 127
        b = (a + 1 + (u >> 15) % 127) & 127
        if d > 0 and bud > 0 and not (u >> 22 & 3):
            x = step(a, d - 1)
            y = step(b, d - 1) if bud > 0 and (u >> 24 & 1) else s[b]
        else:
            x, y = s[a], s[b]
        # 4 bijective-in-x primitives: add, rot-xor, odd-mul, XOR with ring Rule 30 (fixed y, sh).
        if op == 0: z = (x + y) & M
        elif op == 1: z = x ^ rot(y, sh)
        elif op == 2: z = (x * (y | 1)) & M
        else: z = x ^ rot(y, 1) ^ (y | rot(y, 63))
        nv = (w + rot(z ^ g, y) + (g | 1)) & M
        s[i], s[a] = nv, s[a] ^ rot(nv, z)
        s[b] = (s[b] + rot(s[a] ^ z, u)) & M
        g = (g + rot(nv ^ z, sh ^ i) + PHI) & M
        if not ((z ^ g) & 7):  # Threshold cascade: swap + ring neighbors.
            c = (b + 1 + (z >> 25) % 127) & 127
            s[i], s[c] = s[c], s[i]
            s[(c - 1) & 127] ^= rot(z, c)
            s[(c + 1) & 127] = (s[(c + 1) & 127] + rot(nv, g)) & M
        return z

    def pulse(d, cap=0):
        nonlocal p, bud
        if cap: bud = cap
        z = step(p, d)
        p = (p + 1 + ((s[p] ^ z ^ g) >> 32) % 127) & 127
        return z

    # Self-modifying input absorption (length, sign, 64-bit limbs).
    s[0] ^= (len(seeds) * PHI) & M
    for x in seeds:
        n = abs(x)
        s[p] ^= ((2 * max(1, (n.bit_length() + 63) // 64) + (x < 0)) * PHI) & M
        pulse(1, 3)
        while True:
            s[p] ^= ((n & M) + PHI) & M
            pulse(1, 3)
            n >>= 64
            if not n: break

    # Adaptive evolution under a strict primitive-op budget.
    bud, ticks = rounds, 0
    while bud > 0:
        pulse(1 + (g >> 5 & 2))
        ticks += 1
        if trace is not None and ticks % 32 == 0:
            trace.append(tuple(s))

    # Co-evolution of 10 embryonic outputs with each other and the ring.
    out = [s[(p + 13 * i) & 127] for i in range(10)]
    for i in range(20):
        j = i % 10
        peer = out[(j - 1) % 10] ^ rot(out[(j + 1) % 10], g)
        s[p] ^= rot(out[j] ^ peer, i + 1)
        out[j] = (out[j] + rot(pulse(2, 4) ^ peer, g)) & M

    # Rejection mapping: fresh words, bounded work, no modulo fallback.
    return [_release(v, limit, lambda: pulse(1, 2)) for v in out]


if __name__ == '__main__':
    import sys
    print(machine([int(x) for x in sys.argv[1:]] or [25, 88, 88, 5642, 1949]))
