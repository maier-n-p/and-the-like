"""Checks analysis/compare_counts.py against published values.

    python -m unittest discover -s tests
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))

from compare_counts import compare, fisher, wilson  # noqa: E402


class FisherTests(unittest.TestCase):
    def test_lady_tasting_tea(self):
        # Fisher (1935): 3 of 4 cups right against 1 of 4. Two-sided p = 34/70.
        self.assertAlmostEqual(fisher(3, 4, 1, 4), 34 / 70, places=10)

    def test_scipy_documentation_example(self):
        # scipy.stats.fisher_exact([[8, 2], [1, 5]]): two-sided p = 0.03496503496503495.
        self.assertAlmostEqual(fisher(8, 10, 1, 6), 0.03496503496503495, places=12)

    def test_order_of_groups_does_not_matter(self):
        self.assertAlmostEqual(fisher(63, 320, 6, 80), fisher(6, 80, 63, 320), places=12)

    def test_identical_rates_give_p_one(self):
        self.assertAlmostEqual(fisher(10, 40, 5, 20), 1.0, places=12)

    def test_bad_counts_are_refused(self):
        with self.assertRaises(ValueError):
            fisher(5, 4, 1, 4)


class WilsonTests(unittest.TestCase):
    # Newcombe (1998), Statistics in Medicine 17:857-872, Table I, method 3 (Wilson score).
    CASES = [
        (81, 263, 0.2553, 0.3662),
        (15, 148, 0.0624, 0.1605),
        (0, 20, 0.0000, 0.1611),
        (1, 29, 0.0061, 0.1718),
    ]

    def test_newcombe_table(self):
        for k, n, low, high in self.CASES:
            with self.subTest(k=k, n=n):
                got = wilson(k, n)
                self.assertAlmostEqual(got[0], low, delta=0.00051)
                self.assertAlmostEqual(got[1], high, delta=0.00051)

    def test_stays_between_zero_and_one(self):
        self.assertEqual(wilson(0, 5)[0], 0.0)
        self.assertEqual(wilson(5, 5)[1], 1.0)


class CompareTests(unittest.TestCase):
    def test_reproduction_against_table_b1(self):
        # The numbers reported in results-claude-control.md.
        rows = compare(["once", "more", "never"], [63, 221, 36], [6, 67, 7])
        self.assertEqual([round(r["p"], 4) for r in rows], [0.0081, 0.0082, 0.6866])
        self.assertEqual(rows[0]["paper"][1], 320)
        self.assertEqual(rows[0]["ours"][1], 80)

    def test_lengths_must_match(self):
        with self.assertRaises(ValueError):
            compare(["once", "more"], [1, 2, 3], [1, 2, 3])


try:
    import numpy  # noqa: F401
except ImportError:
    numpy = None


@unittest.skipIf(numpy is None, "numpy not installed: the numpy version is optional")
class NumpyVersionTests(unittest.TestCase):
    """The numpy version must give the same numbers as the plain one."""

    def test_same_fisher(self):
        import compare_counts_numpy as N

        for args in [(3, 4, 1, 4), (8, 10, 1, 6), (63, 320, 6, 80), (221, 320, 67, 80), (36, 320, 7, 80), (0, 20, 5, 20)]:
            with self.subTest(args=args):
                self.assertAlmostEqual(N.fisher(*args), fisher(*args), places=10)

    def test_same_wilson(self):
        import compare_counts_numpy as N

        low, high = N.wilson([81, 15, 0, 1], [263, 148, 20, 29])
        for i, (k, n, _, _) in enumerate(WilsonTests.CASES):
            self.assertAlmostEqual(low[i], wilson(k, n)[0], places=12)
            self.assertAlmostEqual(high[i], wilson(k, n)[1], places=12)

    def test_same_comparison(self):
        import compare_counts_numpy as N

        plain = compare(["once", "more", "never"], [63, 221, 36], [6, 67, 7])
        numpy_rows = N.compare(["once", "more", "never"], [63, 221, 36], [6, 67, 7])
        for r1, r2 in zip(plain, numpy_rows):
            self.assertAlmostEqual(r1["p"], r2["p"], places=10)


if __name__ == "__main__":
    unittest.main()
