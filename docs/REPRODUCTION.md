# Reproduction

Offline, Python standard library only, no network:

```sh
bash reproduce.sh
```

This verifies `SHA256SUMS`, runs `scripts/integrity_harness.py` twice and
requires byte-identical output matching the vendored `outputs/harness.log`
and `outputs/harness.json`, then runs `scripts/check_pack.py`. The
self-check transcript is written to `outputs/reproduce_selfcheck.log`,
which is excluded from `SHA256SUMS` by design (it is generated). The
primary digest is `sha256(SHA256SUMS)`, printed by `verify_digests.sh`.

Against a postfiatd checkout at the pin `0085a1ff885d6a446369cf73a4430f75af22be55`:

```sh
python3 scripts/build_inventory.py --pin /path/to/postfiatd --check
python3 scripts/check_pack.py --pin /path/to/postfiatd
```

`outputs/fresh_clone_transcript.log` records exactly this against a fresh
shallow clone fetched by commit SHA. CI (`.github/workflows/ci.yml`) runs
`bash reproduce.sh` on Python 3.12 with no secrets and no network use
beyond checkout/setup.

Harness scope: a deterministic model of the cited constructions (hash
prefixes, sha512-half, inner-node and header hashing, amendment and quorum
arithmetic), not an execution of the compiled node. See `docs/CLAIMS.md`
for what is measured, simulated, and unsupported.
