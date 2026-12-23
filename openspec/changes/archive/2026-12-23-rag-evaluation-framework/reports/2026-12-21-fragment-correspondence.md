# Correspondence of the rebuilt blocks with the historical answers (tasks 2.2 and 3.2)

Run offline on 2026-12-21 with the real local embedder, a disposable database and no model call.

| Check | Result |
|---|---|
| `source_review prepare` over the six archived files: reproducible (answer, rank) pairs | 284 of 284 |
| SHA-256 of `packets.txt` against the one recorded on 2026-12-05 (holds the text of the cited blocks) | identical (`165973eb...`) |
| Golden set digest | identical (`568aef76a3d0...`) |
| SHA-256 of the six answer files | differ on this Windows checkout (CRLF); identical after normalising to LF |
| Retrieval rows of this code (12 top-k/threshold combinations) against the rows stored by the baseline run | identical |
| Two retrieval runs of this code | identical rows, isolation and problems; latency differs |
| Export of the baseline: `answerable` and `follow_up` answers reproducing their stored classification | 32 of 32, none excluded |

**What this does not prove.** The historical files never stored the text of the blocks. The byte
comparison covers the blocks an answer cited (as rebuilt on 2026-12-05 and again today); retrieved
blocks that no answer cited are covered only by the determinism of the rebuild and by equal
retrieval figures.

Retrieval latency observed (p50 about 1.1 s in a throw-away container on this laptop) is not
representative of the deployed stack and is not a baseline.
