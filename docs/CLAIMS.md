# Claim index

Labels: MEASURED = produced by a script/log in this pack; SIMULATED = model behaviour; UNSUPPORTED = not established by this pack and not claimed.

| ID | Label | Claim | Evidence |
|---|---|---|---|
| M-01 | [MEASURED] | 36 inventory entries match the pinned checkout byte-for-byte (excerpt SHA-256 vendored). | outputs/inventory_check.log; data/inventory.json |
| M-02 | [MEASURED] | Deterministic harness: 53 cases, 53 passed, 0 failed; account root, tx root and ledger hash printed in full. | outputs/harness.log; outputs/harness.json |
| M-03 | [MEASURED] | Amendment minima: n=35 needs 27 votes pre-fix and 24 post-fix; n=100 needs 79 pre-fix and 68 post-fix. | outputs/harness.log threshold table |
| M-04 | [MEASURED] | Quorum: n=35/effective 35 -> 24; n=35/effective 20 -> 21 (60% floor); n=100/effective 50 -> 60. | outputs/harness.log quorum table |
| M-05 | [MEASURED] | Negative searches: verifyRoot 0 hits, checkRootHash 0 hits, 80% 6 hits in the searched trees. | outputs/negative_search.log |
| M-06 | [MEASURED] | Fresh clone of the pinned revision verifies the vendored inventory. | outputs/fresh_clone_transcript.log |
| S-01 | [SIMULATED] | Hash-tree tamper, proof, commitment, replay and malformed-governance behaviour as modelled in the harness. | scripts/integrity_harness.py (model, not node execution) |
| U-01 | [UNSUPPORTED] | That this pin is, or is not, deployed on any value-bearing network; deployment state was not measured. | none |
| U-02 | [UNSUPPORTED] | Live network quorum, UNL size, amendment enablement state, or validator behaviour; no live node was queried. | none |
| U-03 | [UNSUPPORTED] | That the C++ node rejects every malformed governance input the model rejects; the harness is a model of the cited paths, not the compiled node. | none |
| U-04 | [UNSUPPORTED] | Exact quorum for very large UNL sizes: the source multiplies by float 0.67f/0.6f, the model uses float64; boundary values may differ. | none |
| U-05 | [UNSUPPORTED] | Performance, memory, or sync behaviour of SHAMap at production ledger sizes; not benchmarked. | none |
| U-06 | [UNSUPPORTED] | Absence of other integrity or governance defects outside the 36 inventoried ranges. | none |
