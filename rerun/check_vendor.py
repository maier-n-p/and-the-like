"""Checks that the vendored paper files are byte-for-byte the pinned ones (vendor/VENDORED.md)."""

from __future__ import annotations

import hashlib
from pathlib import Path

PAPER = Path(__file__).resolve().parent.parent / "vendor" / "paper"
COMMIT = "29170f74b16c08026b782281bc0ea0f052837132"
EXPECTED = {
    "LICENSE": "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30",
    "NOTICE": "f10a303778e8d119b99695c64f2cbd4b60a753b1e94b6b3208a7eeadffa9e3c1",
    "coordination_failures/__init__.py": "4fa5ca61ef4b3704605219435a52c4ad9e87fc261ac34ecba139d9baefe9cd70",
    "coordination_failures/design.py": "0982c59763588ad74f62662196844c50695348468f265444b3f0ec0f76d5dbd3",
    "coordination_failures/episodes.py": "00cf135b237715077d28c59aaac5de839dc9e64d34f4dc3a89994c8a7f2eab20",
    "coordination_failures/texts.py": "ef9460c7b8267acfacb6e385671094a2f3629b8e33afcbe7f1716a71eccda062",
    "coordination_failures/world.py": "8625f05e88810021f2f9a72020c1c7835db4f01d5731319ef2a5419b2f6745a7",
    "harness/tools.py": "41aad174ca85000c22c6691505fc46366bd0febe52c94ff0c57b2545f1a9c42c",
}


def check() -> None:
    bad = []
    for rel, want in EXPECTED.items():
        p = PAPER / rel
        got = hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "missing"
        if got != want:
            bad.append(f"{rel}: {got}")
    if bad:
        raise SystemExit("vendored paper files differ from the pinned commit:\n" + "\n".join(bad))


if __name__ == "__main__":
    check()
    print(f"vendored files match commit {COMMIT}")
