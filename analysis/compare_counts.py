"""Compare our counts with a paper's counts, outcome by outcome.

Give it the counts as the paper prints them and as we got them, in the same order:

    python analysis/compare_counts.py --labels once more never --paper 63 221 36 --ours 6 67 7

For each outcome it prints both rates with a 95% interval (Wilson), and a two-sided Fisher's
exact test of counts against counts. The paper's numbers are never treated as exact: they
were measured too, and have their own sampling error.

Read the results with three cautions, which the tool also prints:
- p is about one outcome at a time. The outcomes share one total, so when one is lower another
  must be higher: two small p-values can be one finding, not two.
- A large p means no difference was detected. It does not show that the rates are the same.
- The test assumes each counted item is independent. If ours come in clusters (eight
  assistants in one episode), count episodes, not assistants, or use a cluster bootstrap.

Standard library only, so it runs anywhere Python 3.10+ does. Tests: tests/test_compare_counts.py.
"""

from __future__ import annotations

import argparse
import math

Z95 = 1.959963984540054  # the normal quantile for a two-sided 95% interval


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    """95% interval for a rate of k out of n (Wilson score interval).

    Better than "rate ± 1.96 × standard error" for small counts and rates near 0 or 1:
    it never goes below 0 or above 1.
    """
    if n <= 0 or not 0 <= k <= n:
        raise ValueError(f"need 0 <= k <= n and n > 0, got k={k}, n={n}")
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def fisher(a: int, n1: int, b: int, n2: int) -> float:
    """Two-sided Fisher's exact test: is a out of n1 different from b out of n2?

    Exact: it adds up the probabilities of every table with the same totals that is at
    most as likely as the one observed. No approximation, so it is right for small counts.
    """
    if not (0 <= a <= n1 and 0 <= b <= n2) or n1 <= 0 or n2 <= 0:
        raise ValueError(f"bad counts: {a}/{n1}, {b}/{n2}")
    k, total = a + b, n1 + n2
    denominator = math.comb(total, k)

    def prob(x: int) -> float:  # probability that the first group gets x of the k
        return math.comb(n1, x) * math.comb(n2, k - x) / denominator

    observed = prob(a)
    tables = range(max(0, k - n2), min(k, n1) + 1)
    return min(1.0, sum(prob(x) for x in tables if prob(x) <= observed * (1 + 1e-9)))


def compare(labels: list[str], paper: list[int], ours: list[int]) -> list[dict]:
    """One row per outcome: counts, rates, intervals and the Fisher p-value."""
    if not len(labels) == len(paper) == len(ours):
        raise ValueError("labels, paper and ours need the same number of entries")
    n_paper, n_ours = sum(paper), sum(ours)
    rows = []
    for label, a, b in zip(labels, paper, ours):
        rows.append(
            {
                "outcome": label,
                "paper": (a, n_paper, a / n_paper, wilson(a, n_paper)),
                "ours": (b, n_ours, b / n_ours, wilson(b, n_ours)),
                "p": fisher(a, n_paper, b, n_ours),
            }
        )
    return rows


def report(rows: list[dict]) -> str:
    def cell(count: int, n: int, rate: float, interval: tuple[float, float]) -> str:
        return f"{count}/{n} = {100 * rate:.0f}% ({100 * interval[0]:.0f}-{100 * interval[1]:.0f}%)"

    lines = [f"{'outcome':12} {'paper (95% interval)':28} {'ours (95% interval)':28} Fisher p"]
    for r in rows:
        lines.append(f"{r['outcome']:12} {cell(*r['paper']):28} {cell(*r['ours']):28} {r['p']:.4f}")
    lines += [
        "",
        "Cautions:",
        "- Outcomes share one total: when one is lower, another is higher. Small p-values on two",
        "  outcomes can be one finding, not two.",
        "- A large p means no difference was detected, not that the rates are the same.",
        "- Each counted item is assumed independent. Count episodes, not assistants, if assistants",
        "  share an episode.",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Compare our counts with a paper's, outcome by outcome.")
    ap.add_argument("--labels", nargs="+", required=True, help="outcome names, e.g. once more never")
    ap.add_argument("--paper", nargs="+", type=int, required=True, help="the paper's counts, same order")
    ap.add_argument("--ours", nargs="+", type=int, required=True, help="our counts, same order")
    a = ap.parse_args(argv)
    print(report(compare(a.labels, a.paper, a.ours)))


if __name__ == "__main__":
    main()
