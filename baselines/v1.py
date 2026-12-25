"""Ouroboros Cell: deterministic self-modifying integer machine."""
M = (1 << 64) - 1
N = 128


def rot(x, n):
    n &= 63
    x &= M
    return ((x << n) | (x >> (64 - n))) & M


def machine(seeds, limit=100, rounds=2048, trace=None):
    seeds = tuple(seeds)
    if not 5 <= len(seeds) <= 10 or not all(type(x) is int for x in seeds):
        raise ValueError('Expected 5–10 integers')
    if not 1 <= limit <= 2**64 or rounds < 128:
        raise ValueError('Invalid limit or rounds')
    # Every cell is simultaneously data, instruction and address material.
    s = [((i + 1)**3 * 0x9E3779B97F4A7C15) & M for i in range(N)]
    stream = bytearray([len(seeds)])
    for x in seeds:
        b = abs(x).to_bytes(max(1, (abs(x).bit_length()+7)//8), 'little')
        stream.extend(str(len(b)).encode() + b':' + bytes([x < 0]) + b)
    p = 0
    for t in range(rounds + len(stream)):
        if t < len(stream):
            s[p] ^= stream[t] + 256*(t+1)
        w = s[p]
        a = (p + 1 + (w >> 3) % 127) % N
        b = (a + 1 + (s[a] >> 11) % 127) % N
        x, y = s[a], s[b]
        mode = (w ^ (x >> 17) ^ (y >> 41)) & 7
        z = ((x+y), (x-y), (x*(y|1)), (x^rot(y,w)),
             (rot(x+y,y)), (x*x+y), (rot(x,w)^y*y),
             ((x^y)*(w|1)))[mode] & M
        # Write back into the executing instruction and its operands.
        s[p] = (w + rot(z ^ y,x) + t + 1) & M
        s[a] = (s[a] ^ rot(s[p],z)) & M
        s[b] = (s[b] + rot(s[a]^z,w)) & M
        c = (b + 1 + (z >> 23) % 127) % N
        s[c], s[p] = s[p], s[c]
        p = (c + 1 + ((s[c]^s[b]) >> 32) % 127) % N
        if trace is not None and t % 128 == 0:
            trace.append(tuple(s))
    # Ten observations of one final shared state, not ten separate runs.
    return [1 + s[(p+13*i)%N] % limit for i in range(10)]


if __name__ == '__main__':
    import sys
    print(machine([int(x) for x in sys.argv[1:]] or [25,88,88,5642,1949]))
