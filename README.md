# postfiatd ledger integrity and governance

Source inventory, deterministic integrity model, and severity-ranked
findings for the ledger-integrity and validator-governance paths of
postfiatd at pinned revision `0085a1ff885d6a446369cf73a4430f75af22be55`: SHAMap hash tree and proof paths,
ledger-header commitment, amendment majority voting, validation quorum,
publisher-list verification, negative-UNL and exclusion voting.

## Key numbers

- 36 file:line inventory entries, excerpts vendored with SHA-256 (`docs/INVENTORY.md`, `data/inventory.json`)
- 53 deterministic harness cases, 53 passed / 0 failed (`outputs/harness.log`)
- Account root (model): `879dec1d9298486371b981d2fcf94c49e4c95ccb47fb72f01b8b1e78a27de0e0`
- Ledger hash (model): `3e146176dba83b391684e453e346d16397411c4250af740883cb4a7f52c3b560`
- Amendment minima at n=35: 27 votes pre-fix (204/256), 24 post-fix (67/100)
- Validation quorum at n=35: 24; 60%-of-UNL floor binds when effective size drops
- 8 findings: HIGH 1 (conditional on mainnet use), MEDIUM 3, LOW 2, INFO 2 (`docs/FINDINGS.md`)
- Claim index: MEASURED 6, SIMULATED 1, UNSUPPORTED 6 (`docs/CLAIMS.md`)

Headline: the validation quorum and post-fix amendment majority are both
67%, while the in-tree documentation still states 80% and the quorum
comment itself says 67% is for devnet/testnet and should revert to 80%
for mainnet (F-01, F-02).

## Run

```sh
bash reproduce.sh          # offline; standard library only
bash verify_digests.sh     # SHA256SUMS check + primary digest
```

`SHA256SUMS` covers every file except itself and the generated
`outputs/reproduce_selfcheck.log`. The primary digest is
`sha256(SHA256SUMS)`. See `docs/REPRODUCTION.md`.

## Layout

- `docs/` — inventory, findings, claim index, reproduction, sources, remediation
- `data/` — machine-readable inventory (with excerpts), findings, claims
- `scripts/` — inventory builder/checker, integrity harness, pack checker
- `outputs/` — unedited harness, inventory, negative-search, environment,
  and fresh-clone transcripts
