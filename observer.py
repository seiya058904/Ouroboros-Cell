"""Ouroboros Cell Evolution Observatory (standalone, zero dependencies).

Inspects the real internal dynamics of Ouroboros Cell:
  - 128-cell ring bit-density & space-time evolution
  - Butterfly-effect perturbation spread (seeds vs seeds[0]+1)
  - Emergent recursive composite expression trees & threshold cascades
  - Co-evolution of the 10 embryonic outputs before release

Usage:
  python3 observer.py [seed1 seed2 ...]
  python3 observer.py --html observatory.html [seed1 seed2 ...]
"""
import collections
import html
import json
import re
import sys
import ouroboros_cell as oc

OP_NAMES = ("add", "rxor", "omul", "r30xor")


def run_instrumented(seeds, limit=100, rounds=512, *, force_zero=False):
    """Mirror ouroboros_cell.machine exactly while recording internal telemetry."""
    M, N, PHI, rot = oc.M, oc.N, oc.PHI, oc.rot
    seeds = tuple(seeds)
    s = [((i + 1) ** 3 * PHI) & M for i in range(N)]
    p, g, bud = 0, PHI, 0

    if not 5 <= len(seeds) <= 10 or not all(type(x) is int for x in seeds):
        raise ValueError('Expected 5-10 integers')
    if type(limit) is not int or type(rounds) is not int or not 1 <= limit <= 1 << 64 or rounds < 128:
        raise ValueError('Invalid limit or rounds')
    if force_zero:
        s, g = [0] * N, 0

    ops = collections.Counter()
    trees = collections.Counter()
    depths = collections.Counter()
    cascades = 0
    visited = set()
    touched = set()
    snapshots = []
    tree_log = []

    def step(i, d):
        nonlocal g, bud, cascades
        bud -= 1
        visited.add(i)
        w = s[i]
        u = rot(w ^ g, g)
        op, sh = u & 3, (u >> 2) & 63
        ops[op] += 1
        a = (i + 1 + (u >> 8) % 127) & 127
        b = (a + 1 + (u >> 15) % 127) & 127
        touched.update((i, a, b))
        if d > 0 and bud > 0 and not (u >> 22 & 3):
            x, ta, da = step(a, d - 1)
            if bud > 0 and (u >> 24 & 1):
                y, tb, db = step(b, d - 1)
            else:
                y, tb, db = s[b], f"c{b}", 0
            sig = f"{OP_NAMES[op]}({ta}, {tb})"
            d_used = 1 + max(da, db)
        else:
            x, y = s[a], s[b]
            sig = OP_NAMES[op]
            d_used = 0
        if op == 0: z = (x + y) & M
        elif op == 1: z = x ^ rot(y, sh)
        elif op == 2: z = (x * (y | 1)) & M
        else: z = x ^ rot(y, 1) ^ (y | rot(y, 63))
        nv = (w + rot(z ^ g, y) + (g | 1)) & M
        s[i], s[a] = nv, s[a] ^ rot(nv, z)
        s[b] = (s[b] + rot(s[a] ^ z, u)) & M
        g = (g + rot(nv ^ z, sh ^ i) + PHI) & M
        if not ((z ^ g) & 7):
            cascades += 1
            c = (b + 1 + (z >> 25) % 127) & 127
            s[i], s[c] = s[c], s[i]
            s[(c - 1) & 127] ^= rot(z, c)
            s[(c + 1) & 127] = (s[(c + 1) & 127] + rot(nv, g)) & M
            touched.update((c, (c - 1) & 127, (c + 1) & 127))
        return z, sig, d_used

    def pulse(d, cap=0):
        nonlocal p, bud
        if cap: bud = cap
        z, sig, du = step(p, d)
        p = (p + 1 + ((s[p] ^ z ^ g) >> 32) % 127) & 127
        return z, sig, du

    # Input absorption (skipped only for the explicit forced-zero experiment).
    if not force_zero:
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
    snapshots.append(tuple(s))
    snapshot_ticks = [0]

    # Adaptive evolution
    bud, ticks = rounds, 0
    while bud > 0:
        _, sig, du = pulse(1 + (g >> 5 & 2))
        trees[sig] += 1
        depths[du] += 1
        ticks += 1
        if du >= 1 and len(tree_log) < 24:
            tree_log.append((ticks, du, sig))
        if ticks % 16 == 0:
            snapshots.append(tuple(s))
            snapshot_ticks.append(ticks)
    if snapshot_ticks[-1] != ticks:
        snapshots.append(tuple(s))
        snapshot_ticks.append(ticks)

    # Co-evolution of 10 embryonic outputs
    out = [s[(p + 13 * i) & 127] for i in range(10)]
    out_history = [[1 + v % limit for v in out]]
    for i in range(20):
        j = i % 10
        peer = out[(j - 1) % 10] ^ rot(out[(j + 1) % 10], g)
        s[p] ^= rot(out[j] ^ peer, i + 1)
        z, _, _ = pulse(2, 4)
        out[j] = (out[j] + rot(z ^ peer, g)) & M
        if (i + 1) % 2 == 0:
            out_history.append([1 + v % limit for v in out])

    # Bounded rejection mapping; compare both traces and output to production.
    res = [oc._release(v, limit, lambda: pulse(1, 2)[0]) for v in out]
    if not force_zero:
        core_trace = []
        assert res == oc.machine(seeds, limit=limit, rounds=rounds, trace=core_trace)
        assert core_trace == [v for t, v in zip(snapshot_ticks, snapshots) if t and t % 32 == 0]

    return {
        "seeds": list(seeds),
        "output": res,
        "ticks": ticks,
        "total_evals": sum(ops.values()),
        "ops": {OP_NAMES[k]: ops[k] for k in range(4)},
        "depths": dict(sorted(depths.items())),
        "distinct_trees": len({re.sub(r"c\d+", "cell", sig) for sig in trees}),
        "distinct_recursive_trees": len({re.sub(r"c\d+", "cell", sig) for sig in trees if "(" in sig}),
        "distinct_address_signatures": len(trees),
        "sample_trees": tree_log[:12],
        "cascades": cascades,
        "visited_cells": len(visited),
        "touched_cells": len(touched),
        "snapshots": snapshots,
        "snapshot_ticks": snapshot_ticks,
        "limit": limit,
        "out_history": out_history,
    }


def render_terminal(base, pert):
    shades = " .:-=+*#%@"
    print("=" * 72)
    print(f"  Ouroboros Cell v2 · Evolution Observatory")
    print("=" * 72)
    print(f"  Seed A : {base['seeds']}  ->  {base['output']}")
    print(f"  Seed B : {pert['seeds']}  ->  {pert['output']}")
    print(f"  Stats  : {base['ticks']} root ticks | {base['total_evals']} primitive evals | "
          f"{base['cascades']} cascades | {base['distinct_trees']} distinct opcode trees (including leaves)")
    print(f"  Trees  : {base['distinct_recursive_trees']} recursive shapes | {base['distinct_address_signatures']} address-annotated signatures")
    print(f"  Ops    : {base['ops']} | Depths: {base['depths']}")
    print(f"  Cells  : {base['visited_cells']}/128 executed | {base['touched_cells']}/128 touched")
    print("\n  Butterfly-Effect Diffusion Map (Seed A vs Seed B, 128 cells -> 64 cols):")
    pairs = aligned_snapshots(base, pert)
    for tick, sa, sb in pairs:
        diff_cells = sum(x != y for x, y in zip(sa, sb))
        diff_bits = sum((x ^ y).bit_count() for x, y in zip(sa, sb))
        row = []
        for c in range(0, 128, 2):
            b = ((sa[c] ^ sb[c]).bit_count() + (sa[c+1] ^ sb[c+1]).bit_count()) / 128.0
            row.append(shades[min(len(shades) - 1, int(b * len(shades)))])
        print(f"  t={tick:3d} |{''.join(row)}| {diff_cells:3d}/128 ({diff_bits/8192*100:4.1f}% bits)")
    print("\n  Sample Emergent Recursive Expression Trees (tick, depth, structure):")
    for t, d, sig in base["sample_trees"][:8]:
        print(f"    tick {t:3d} [depth {d}]: {sig}")
    print("\n  Output Organ Co-Evolution (10 embryonic outputs -> final release):")
    print(f"    Projected initial: {base['out_history'][0]}")
    print(f"    Projected midway : {base['out_history'][len(base['out_history'])//2]}")
    print(f"    Released: {base['output']}")
    print("=" * 72)


def aligned_snapshots(base, pert):
    a = dict(zip(base["snapshot_ticks"], base["snapshots"]))
    b = dict(zip(pert["snapshot_ticks"], pert["snapshots"]))
    return [(t, a[t], b[t]) for t in sorted(a.keys() & b.keys())]


def export_html(path, base, pert):
    pairs = aligned_snapshots(base, pert)
    state_grid = [[v.bit_count() for v in a] for _, a, _ in pairs]
    diff_grid = [[(x ^ y).bit_count() for x, y in zip(a, b)] for _, a, b in pairs]
    diff_curve = [round(sum(row) / 81.92, 2) for row in diff_grid]
    payload = {
        "seedA": base["seeds"],
        "ticks": [t for t, _, _ in pairs],
        "limit": base["limit"],
        "outA": base["output"],
        "seedB": pert["seeds"],
        "outB": pert["output"],
        "stats": {
            "ticks": base["ticks"],
            "evals": base["total_evals"],
            "cascades": base["cascades"],
            "distinct_trees": base["distinct_trees"],
            "ops": base["ops"],
            "depths": base["depths"],
            "visited": base["visited_cells"],
            "touched": base["touched_cells"],
        },
        "trees": base["sample_trees"],
        "outHistory": base["out_history"],
        "stateGrid": state_grid,
        "diffGrid": diff_grid,
        "diffCurve": diff_curve,
    }
    tree_rows = "".join(
        f"<tr><td>tick {t}</td><td>depth {d}</td><td><code>{html.escape(sig)}</code></td></tr>"
        for t, d, sig in base["sample_trees"]
    )
    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ouroboros Cell v2 · Evolution Observatory</title>
<style>
  :root {{ --bg:#0d1117; --card:#161b22; --border:#30363d; --fg:#e6edf3; --muted:#8b949e; --accent:#58a6ff; --hot:#f78166; --ok:#3fb950; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:28px 20px 60px; background:var(--bg); color:var(--fg); font:14px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }}
  .wrap {{ max-width:1060px; margin:0 auto; }}
  h1 {{ font-size:26px; margin:0 0 6px; letter-spacing:-0.3px; }}
  .sub {{ color:var(--muted); margin:0 0 24px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:12px; margin-bottom:20px; }}
  .kpi {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:14px 16px; }}
  .kpi .lbl {{ font-size:12px; color:var(--muted); text-transform:uppercase; letter-spacing:.5px; }}
  .kpi .val {{ font-size:22px; font-weight:700; margin-top:4px; color:var(--accent); }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:18px 20px; margin-bottom:18px; }}
  h2 {{ font-size:16px; margin:0 0 8px; }}
  .note {{ font-size:13px; color:var(--muted); margin:0 0 12px; }}
  canvas {{ width:100%; height:auto; border-radius:8px; border:1px solid var(--border); background:#090c10; display:block; }}
  code {{ font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; font-size:12.5px; background:#0d1117; padding:2px 6px; border-radius:5px; color:#a5d6ff; }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th, td {{ text-align:left; padding:7px 10px; border-bottom:1px solid var(--border); }}
  th {{ color:var(--muted); font-weight:600; }}
  .pill {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:12px; background:#21262d; margin-right:6px; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>Ouroboros Cell v2 · Evolution Observatory</h1>
  <p class="sub">Real telemetry from <code>ouroboros_cell.py</code> — zero fake animation. Comparing Seed A <code>{html.escape(str(base['seeds']))}</code> vs Seed B <code>{html.escape(str(pert['seeds']))}</code>.</p>

  <div class="grid">
    <div class="kpi"><div class="lbl">Primitive Evals</div><div class="val">{base['total_evals']}</div><div class="note">{base['ticks']} root ticks</div></div>
    <div class="kpi"><div class="lbl">Opcode Trees</div><div class="val">{base['distinct_trees']}</div><div class="note">Emerged from 4 primitives</div></div>
    <div class="kpi"><div class="lbl">Threshold Cascades</div><div class="val">{base['cascades']}</div><div class="note">Small-world swaps + ripples</div></div>
    <div class="kpi"><div class="lbl">Ring Coverage</div><div class="val">{base['touched_cells']}/128</div><div class="note">{base['visited_cells']}/128 executed as code</div></div>
  </div>

  <div class="card">
    <h2>1. Butterfly-Effect Perturbation Map (Seed A XOR Seed B)</h2>
    <p class="note">X-axis: 128 cells in the ring. Y-axis: shared evolution ticks (every 16 root ticks; shared final tick if available). Brightness encodes Hamming distance (0 to 64 bits) per cell between inputs differing by +1 in the first integer.</p>
    <canvas id="diffCanvas" width="896" height="260"></canvas>
    <p class="note" style="margin-top:10px;">Final Outputs — Seed A: <code>{html.escape(str(base['output']))}</code> &nbsp;|&nbsp; Seed B: <code>{html.escape(str(pert['output']))}</code></p>
  </div>

  <div class="card">
    <h2>2. 128-Cell Ring Bit-Density Space-Time (Seed A)</h2>
    <p class="note">Recorded 1-bit density (0–64 bits) of every 64-bit cell across evolution ticks. 32 bits corresponds to 50% density.</p>
    <canvas id="stateCanvas" width="896" height="240"></canvas>
  </div>

  <div class="card">
    <h2>3. Emergent Recursive Program Trees (Sampled from This Run)</h2>
    <p class="note">Primitives: <code>add</code> (mod 2^64), <code>rxor</code> (state-rotated XOR), <code>omul</code> (odd-multiplier bijective mix), <code>r30xor</code> (XOR with a 64-bit ring Rule 30 update). Cells dynamically invoke other cells as sub-programs up to depth 3.</p>
    <table><thead><tr><th>Tick</th><th>Depth</th><th>Composite Operator Expression</th></tr></thead><tbody>{tree_rows}</tbody></table>
  </div>

  <div class="card">
    <h2>4. Output Organ Co-Evolution Trajectory (10 Embryonic Outputs)</h2>
    <p class="note">Before release, the 10 embryonic outputs interact with their neighbors and perturb the 128-cell ring for 20 coupled rounds. Chart shows provisional modulo projections, not rejection-sampled releases.</p>
    <canvas id="outCanvas" width="896" height="200"></canvas>
  </div>
</div>
<script>
const D = {json.dumps(payload)};
function drawHeatmap(id, grid, mode) {{
  const c = document.getElementById(id), ctx = c.getContext('2d');
  const rows = grid.length, cols = 128;
  const cw = c.width / cols, ch = c.height / rows;
  for (let r = 0; r < rows; r++) {{
    for (let x = 0; x < cols; x++) {{
      const v = grid[r][x] / 64;
      if (mode === 'diff') {{
        const R = Math.min(255, Math.floor(v * 380));
        const G = Math.min(255, Math.floor(Math.max(0, v - 0.25) * 280));
        const B = Math.min(255, Math.floor(v * 140));
        ctx.fillStyle = `rgb(${{R}},${{G}},${{B}})`;
      }} else {{
        const R = Math.floor(20 + v * 70);
        const G = Math.floor(40 + v * 170);
        const B = Math.floor(90 + v * 165);
        ctx.fillStyle = `rgb(${{R}},${{G}},${{B}})`;
      }}
      ctx.fillRect(x * cw, r * ch, Math.ceil(cw), Math.ceil(ch));
    }}
  }}
}}
drawHeatmap('diffCanvas', D.diffGrid, 'diff');
drawHeatmap('stateCanvas', D.stateGrid, 'state');

(function drawOut() {{
  const c = document.getElementById('outCanvas'), ctx = c.getContext('2d');
  const hist = D.outHistory, steps = hist.length;
  const colors = ['#58a6ff','#f78166','#3fb950','#d2a8ff','#ffa657','#79c0ff','#ff7b72','#56d364','#e3b341','#a5d6ff'];
  const pad = 28, w = c.width - pad * 2, h = c.height - pad * 2;
  ctx.strokeStyle = '#30363d'; ctx.lineWidth = 1;
  ctx.strokeRect(pad, pad, w, h);
  for (let slot = 0; slot < 10; slot++) {{
    ctx.beginPath(); ctx.strokeStyle = colors[slot]; ctx.lineWidth = 2;
    for (let t = 0; t < steps; t++) {{
      const x = pad + (t / (steps - 1)) * w;
      const y = pad + h - ((hist[t][slot] - 1) / Math.max(1, D.limit - 1)) * h;
      if (t === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }}
    ctx.stroke();
  }}
}})();
</script>
</body>
</html>"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)


def main():
    args = sys.argv[1:]
    html_out = None
    if len(args) >= 2 and args[0] == "--html":
        html_out = args[1]
        args = args[2:]
    seeds = [int(x) for x in args] if args else [25, 88, 88, 5642, 1949]
    pert_seeds = [seeds[0] + 1, *seeds[1:]]
    base = run_instrumented(seeds)
    pert = run_instrumented(pert_seeds)
    render_terminal(base, pert)
    if html_out:
        export_html(html_out, base, pert)
        print(f"Saved standalone HTML observatory to: {html_out}")


if __name__ == "__main__":
    main()
