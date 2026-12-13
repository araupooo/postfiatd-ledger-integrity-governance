# Sources

Primary source: postfiatd source tree at pinned revision
`0085a1ff885d6a446369cf73a4430f75af22be55` (2026-10-10, merge of upstream-hardening-1.0.9), read from a local
checkout and cross-checked against a fresh clone fetched by commit SHA
from https://github.com/postfiatorg/postfiatd.git
(`outputs/fresh_clone_transcript.log`). All file:line citations are in
`docs/INVENTORY.md` with vendored excerpts in `data/inventory.json`.

In-tree references cited by the source itself: the quorum derivation
comment in `ValidatorList::calculateQuorum` (V-01) references Theorem 8 of
the XRP Ledger Consensus Protocol analysis (arXiv:1802.07242) and states
the 67% value is for devnet/testnet with 80% to be restored for mainnet.
No live node, endpoint, or external service was queried for this pack;
deployment and live-network claims are listed as UNSUPPORTED in
`docs/CLAIMS.md`.
