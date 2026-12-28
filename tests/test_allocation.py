import itertools
import json
import random
import subprocess
import sys
import unittest
from fractions import Fraction
from math import floor, ceil
from penny_matrix import allocate


def reference_quotas(totals, weights):
    return [[Fraction(t * weight, sum(row)) for weight in row]
            for t, row in zip(totals, weights)]


class AllocationTests(unittest.TestCase):
    def assert_valid(self, totals, weights):
        result = allocate(totals, weights)
        quotas = reference_quotas(totals, weights)
        self.assertEqual(list(map(sum, result.shares)), list(totals))
        expected = [sum(col) for col in zip(*quotas)]
        self.assertEqual(result.exact_column_totals, tuple(expected))
        self.assertEqual(result.column_totals, tuple(map(sum, zip(*result.shares))))
        for actual, exact in zip(result.column_totals, expected):
            self.assertIn(actual, (floor(exact), ceil(exact)))
        for row, qr, wr in zip(result.shares, quotas, weights):
            for actual, exact, weight in zip(row, qr, wr):
                self.assertIn(actual, (floor(exact), ceil(exact)))
                if weight == 0:
                    self.assertEqual(actual, 0)
        return result

    def test_ten_equal_rows(self):
        r = self.assert_valid([1]*10, [[1,1,1]]*10)
        self.assertEqual(sorted(r.column_totals), [3,3,4])
        self.assertEqual(r, allocate([1]*10, [[1,1,1]]*10))

    def test_exact_column_totals(self):
        r = self.assert_valid([1,1,1], [[1,1,1]]*3)
        self.assertEqual(r.column_totals, (1,1,1))

    def test_varying_weights_and_credits(self):
        self.assert_valid([101,259,-19,7,0], [[1,2,0],[1,0,1],[1,2,1],[0,2,1],[1,1,1]])

    def test_integral_zero_and_single(self):
        self.assertEqual(self.assert_valid([0,-20,8], [[1],[3],[1]]).shares, ((0,),(-20,),(8,)))
        self.assertEqual(self.assert_valid([12], [[1,2,3]]).shares, ((2,4,6),))

    def test_large_exact_values(self):
        self.assert_valid([10**39+17, -(10**39+13), 1], [[10**14,1,7],[1,10**14,7],[1,2,3]])

    def test_exhaustive_small_independent_oracle(self):
        # Exhaustively enumerate legal floor/ceiling choices, then check our
        # solution is a member of the feasible set, not just close numerically.
        vectors = [w for w in itertools.product(range(2),repeat=3) if any(w)]
        count = 0
        for totals in itertools.product(range(-2,3),repeat=2):
            for w in itertools.product(vectors,repeat=2):
                quota = reference_quotas(totals,w)
                choices = [tuple(set((floor(q),ceil(q)))) for row in quota for q in row]
                columns = list(map(sum,zip(*quota)))
                feasible = set()
                for flat in itertools.product(*choices):
                    matrix = (flat[:3],flat[3:])
                    if tuple(map(sum,matrix)) == totals and all(
                        floor(q)<=x<=ceil(q) for x,q in zip(map(sum,zip(*matrix)), columns)
                    ):
                        feasible.add(matrix)
                self.assertTrue(feasible)
                self.assertIn(allocate(totals,w).shares, feasible)
                count += 1
        self.assertEqual(count, 1225)

    def test_random_batches(self):
        rng = random.Random(20261228)
        for _ in range(500):
            m,n = rng.randrange(1,20),rng.randrange(1,15)
            totals = [rng.randrange(-100000,100001) for _ in range(m)]
            weights = [[rng.randrange(0,13) for _ in range(n)] for _ in range(m)]
            for row in weights:
                if not any(row): row[0] = 1
            self.assert_valid(totals,weights)

    def test_maximum_dimensions(self):
        r = self.assert_valid([1]*200, [[1]*100]*200)
        self.assertEqual(r.column_totals, (2,)*100)

    def test_invalid(self):
        for totals,weights in [([],[]),([1],[]),([1],[[]]),([1],[[0]]),([1],[[1,-1]]),
                               ([1.0],[[1]]),([True],[[1]]),([1],[[True]]),
                               ([1],[[1.5]]),([10**40],[[1]]),([1],[[10**15]]),
                               ([1,2],[[1],[1,2]]),([1]*201,[[1]]*201),([1],[[1]*101])]:
            with self.subTest(totals=totals,weights=weights), self.assertRaises(ValueError):
                allocate(totals,weights)

    def test_cli(self):
        r = subprocess.run([sys.executable,"-m","penny_matrix"],input='{"totals":[1,1,1],"weights":[[1,1,1],[1,1,1],[1,1,1]]}', text=True, capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)["column_totals"],[1,1,1])
        for invalid in ("not json", "[]", '{"totals":[1],"weights":[[0]]}', '{"totals":[true],"weights":[[1]]}'):
            r = subprocess.run([sys.executable,"-m","penny_matrix"],input=invalid,text=True,capture_output=True)
            self.assertEqual(r.returncode,2)
            self.assertFalse(r.stdout)


if __name__ == "__main__":
    unittest.main()
