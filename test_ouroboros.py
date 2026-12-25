"""Independent release regressions; run python3 -m unittest -v."""
import ast
import itertools
import pathlib
import unittest
import ouroboros_cell as oc
from observer import run_instrumented, aligned_snapshots

SOURCE = pathlib.Path(oc.__file__).read_text()
SEED = [25, 88, 88, 5642, 1949]


class ReleaseTests(unittest.TestCase):
    def test_known_vectors(self):
        self.assertEqual(oc.machine(SEED), [53,24,96,66,56,68,13,12,44,43])
        self.assertEqual(oc.machine([26,*SEED[1:]]), [44,19,85,80,20,97,8,5,13,13])

    def test_old_sign_collision(self):
        m = ((oc.PHI ^ ((1+oc.PHI)&oc.M) ^ ((2*oc.PHI)&oc.M))-oc.PHI)&oc.M
        self.assertNotEqual(m, 0)
        a, b = [1,0,0,0,0], [-m,0,0,0,0]
        self.assertNotEqual(oc.machine(a, 1<<64), oc.machine(b, 1<<64))
        # Verify the algebraic collision on the original v2 absorption expression.
        self.assertEqual(oc.PHI ^ ((1+oc.PHI)&oc.M), ((2*oc.PHI)&oc.M) ^ ((m+oc.PHI)&oc.M))

    def test_primitive_inverses_and_rule30(self):
        # Extract the production expressions rather than testing a separate implementation.
        node = next(n for n in ast.walk(ast.parse(SOURCE))
                    if isinstance(n, ast.If) and ast.unparse(n.test) == 'op == 0')
        code = []
        for _ in range(3):
            code.append(compile(ast.Expression(node.body[0].value), '<primitive>', 'eval'))
            node = node.orelse[0]
        code.append(compile(ast.Expression(node.value), '<primitive>', 'eval'))
        for x,y,sh in itertools.product((0,1,oc.M,0x123456789abcdef0),
                                       (0,1,2,oc.M,0x987654321abcdef0), (0,1,63)):
            z = [eval(c, {'x':x,'y':y,'sh':sh,'M':oc.M,'rot':oc.rot}) for c in code]
            # Wolfram 30 = left XOR (center OR right), with wraparound.
            rule = sum((((y>>((i-1)%64))&1) ^ (((y>>i)&1) | ((y>>((i+1)%64))&1)))<<i
                       for i in range(64))
            self.assertEqual(z[3], x ^ rule)
            self.assertEqual((z[0]-y)&oc.M, x)
            self.assertEqual(z[1]^oc.rot(y,sh), x)
            self.assertEqual((z[2]*pow(y|1,-1,1<<64))&oc.M, x)
            self.assertEqual(z[3]^rule, x)

    def test_boundaries_and_budget(self):
        for limit in (1,2,100,(1<<63)+1,3<<62,1<<64):
            bound = (1<<64)-(1<<64)%limit
            self.assertEqual(oc._release(bound-1,limit,lambda:self.fail('unexpected redraw')),limit)
            if bound < 1<<64:
                self.assertEqual(oc._release(bound,limit,lambda:0),1)
                count = []
                def bad():
                    count.append(1)
                    return oc.M
                with self.assertRaises(RuntimeError):
                    oc._release(oc.M,limit,bad)
                self.assertEqual(len(count),128)
                draws = iter([oc.M]*127 + [0])
                self.assertEqual(oc._release(oc.M,limit,lambda:next(draws)),1)
            out=oc.machine(SEED,limit)
            self.assertEqual(len(out),10)
            self.assertTrue(all(type(v) is int and 1<=v<=limit for v in out))
        for limit,rounds in ((0,512),(2**64+1,512),(1.5,512),(True,512),(100,127),(100,128.5),(100,True)):
            with self.assertRaises(ValueError):
                oc.machine(SEED,limit,rounds)

    def test_instrumentation(self):
        for seed in (SEED,[0]*5,[0]*10,[-1,0,1,2**64, -(2**130)],list(range(6)),list(range(10))):
            for limit in (100, 3<<62, 1<<64):
                for rounds in (128, 512):
                    record=run_instrumented(seed,limit,rounds)
                    self.assertEqual(sum(record['depths'].values()),record['ticks'])
                    self.assertIn(record['distinct_trees'] - record['distinct_recursive_trees'], range(1,5))
                    self.assertLessEqual(record['distinct_trees'],record['distinct_address_signatures'])

    def test_forced_zero_production(self):
        # Exercise the actual production code with exactly its initialization
        # and absorption replaced, not just the observer's mirrored engine.
        start = SOURCE.index('    # Self-modifying input absorption')
        end = SOURCE.index('    # Adaptive evolution',start)
        source = SOURCE[:start]+'    s, p, g = [0]*N, 0, 0\n'+SOURCE[end:]
        source = source.replace('    # Co-evolution of 10', '    trace.append(tuple(s))\n    # Co-evolution of 10')
        ns = {}
        exec(compile(source,'<forced-zero production>','exec'),ns)
        trace=[]
        out=ns['machine']([0]*5, trace=trace)
        mirror=run_instrumented([0]*5,force_zero=True)
        self.assertEqual(trace[-1],mirror['snapshots'][-1])
        self.assertEqual(out,mirror['output'])
        self.assertEqual(sum(bool(x) for x in trace[-1]),128)

    def test_no_external_randomness(self):
        imports = [n for n in ast.walk(ast.parse(SOURCE)) if isinstance(n, (ast.Import, ast.ImportFrom))]
        self.assertEqual([ast.unparse(n) for n in imports], ['import sys'])

    def test_aligned_ticks(self):
        a,b = (run_instrumented([n,*SEED[1:]]) for n in (25,26))
        for tick,x,y in aligned_snapshots(a,b):
            self.assertEqual(x,a['snapshots'][a['snapshot_ticks'].index(tick)])
            self.assertEqual(y,b['snapshots'][b['snapshot_ticks'].index(tick)])
        self.assertNotEqual(a['snapshot_ticks'][-1],b['snapshot_ticks'][-1])


if __name__ == '__main__':
    unittest.main()
