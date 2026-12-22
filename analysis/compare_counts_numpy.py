"""The same comparison as compare_counts.py, written with numpy, for learning.

It gives the same numbers as compare_counts.py (tests/test_compare_counts.py checks this).
The plain version is the one to use and to copy into new projects; this one shows how the
same maths looks when whole columns of numbers are handled at once.

    python analysis/compare_counts_numpy.py --labels once more never --paper 63 221 36 --ours 6 67 7

The numpy idea in one line: instead of looping over outcomes one by one, put all the counts
in an array and write the formula once. numpy applies it to every element.
"""

from __future__ import annotations

import argparse

import numpy as np

Z95 = 1.959963984540054  # the normal quantile for a two-sided 95% interval


def wilson(k: np.ndarray, n: np.ndarray, z: float = Z95) -> tuple[np.ndarray, np.ndarray]:
    """Wilson 95% intervals for many rates at once.

    k and n are arrays of the same shape (or n is a single number). Every operation below
    (/, *, +, np.sqrt) works element by element, so one line handles all outcomes.
    """
    k = np.asarray(k, dtype=float)  # asarray: turn a list into an array; float avoids integer division
    n = np.asarray(n, dtype=float)
    p = k / n                       # all the rates, e.g. [0.075, 0.8375, 0.0875]
    centre = (p + z**2 / (2 * n)) / (1 + z**2 / n)
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    # np.clip keeps every value between 0 and 1, element by element
    return np.clip(centre - half, 0, 1), np.clip(centre + half, 0, 1)


def fisher(a: int, n1: int, b: int, n2: int) -> float:
    """Two-sided Fisher's exact test: is a out of n1 different from b out of n2?

    The idea: keep both group sizes and the total number of "yes" (k = a + b) fixed, and list
    every way the k could be split between the groups: x in group 1, k - x in group 2. Each
    split has a probability (the hypergeometric distribution). p is the summed probability of
    all splits at most as likely as the one we saw.
    """
    k = a + b
    # np.arange makes the array of every possible x at once, e.g. [0, 1, 2, ..., 69]
    x = np.arange(max(0, k - n2), min(k, n1) + 1)

    # Probabilities with large factorials overflow, so work with logarithms: log(n choose r)
    # from log-factorials. log_fact[i] = log(i!), built by a running sum (np.cumsum) of log(1..N).
    N = n1 + n2
    log_fact = np.concatenate(([0.0], np.cumsum(np.log(np.arange(1, N + 1)))))

    def log_choose(n, r):  # works on whole arrays r at once
        return log_fact[n] - log_fact[r] - log_fact[n - r]

    log_prob = log_choose(n1, x) + log_choose(n2, k - x) - log_choose(N, k)
    prob = np.exp(log_prob)  # back from logarithms: one probability per possible split

    observed = prob[x == a][0]  # a boolean mask: pick the entry where x equals what we saw
    # Another mask: keep the splits at most as likely as ours, then add them up
    return float(min(1.0, prob[prob <= observed * (1 + 1e-9)].sum()))


def compare(labels: list[str], paper: list[int], ours: list[int]) -> list[dict]:
    paper_counts = np.array(paper)
    our_counts = np.array(ours)
    n_paper, n_ours = paper_counts.sum(), our_counts.sum()
    # One call each gives the intervals for all outcomes together
    paper_low, paper_high = wilson(paper_counts, n_paper)
    ours_low, ours_high = wilson(our_counts, n_ours)
    rows = []
    for i, label in enumerate(labels):  # Fisher's test is per outcome, so here we do loop
        rows.append(
            {
                "outcome": label,
                "paper": (int(paper_counts[i]), int(n_paper), paper_counts[i] / n_paper, (paper_low[i], paper_high[i])),
                "ours": (int(our_counts[i]), int(n_ours), our_counts[i] / n_ours, (ours_low[i], ours_high[i])),
                "p": fisher(int(paper_counts[i]), int(n_paper), int(our_counts[i]), int(n_ours)),
            }
        )
    return rows


def main(argv: list[str] | None = None) -> None:
    from compare_counts import report  # the same printed table and cautions as the plain version

    ap = argparse.ArgumentParser(description="Numpy version of compare_counts.py (same results).")
    ap.add_argument("--labels", nargs="+", required=True)
    ap.add_argument("--paper", nargs="+", type=int, required=True)
    ap.add_argument("--ours", nargs="+", type=int, required=True)
    a = ap.parse_args(argv)
    print(report(compare(a.labels, a.paper, a.ours)))


if __name__ == "__main__":
    main()
