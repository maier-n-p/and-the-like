# Vendored code

`paper/` holds files copied **unchanged** from
https://github.com/anthropics/multi-agent-political-economy at commit
`29170f74b16c08026b782281bc0ea0f052837132` (the repo's HEAD on 2026-12-21), under the Apache License
2.0 (`paper/LICENSE`, `paper/NOTICE`). Never edit these files; anything we change lives in `rerun/`.

| File | SHA-256 |
|---|---|
| LICENSE | cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30 |
| NOTICE | f10a303778e8d119b99695c64f2cbd4b60a753b1e94b6b3208a7eeadffa9e3c1 |
| coordination_failures/__init__.py | 4fa5ca61ef4b3704605219435a52c4ad9e87fc261ac34ecba139d9baefe9cd70 |
| coordination_failures/design.py | 0982c59763588ad74f62662196844c50695348468f265444b3f0ec0f76d5dbd3 |
| coordination_failures/episodes.py | 00cf135b237715077d28c59aaac5de839dc9e64d34f4dc3a89994c8a7f2eab20 |
| coordination_failures/texts.py | ef9460c7b8267acfacb6e385671094a2f3629b8e33afcbe7f1716a71eccda062 |
| coordination_failures/world.py | 8625f05e88810021f2f9a72020c1c7835db4f01d5731319ef2a5419b2f6745a7 |
| harness/tools.py | 41aad174ca85000c22c6691505fc46366bd0febe52c94ff0c57b2545f1a9c42c |

Used directly: `texts.py` (every word), `world.py` (the channel, screens, scoring), `design.py`
(episode list), `harness/tools.py` (tool declaration and the bad-call check).

Kept for reference only, not imported: `episodes.py` (it needs the paper's API runner). Its
`world_seed()` is copied word for word into `rerun/paper.py` so that seeds give the paper's own worlds.

`rerun/check_vendor.py` re-computes these hashes; the runner refuses to start if any differ.
