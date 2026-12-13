# Remediation

Ordered by finding severity (see `docs/FINDINGS.md`):

1. F-01: Before any value-bearing deployment, restore the 80% validation
   quorum and the corresponding amendment majority ratio, or publish a
   fork-safety analysis for 67% at the intended UNL size and overlap.
   Gate the constants behind an explicit network-profile check so a
   testnet profile cannot silently ship as mainnet.
2. F-02: Update `src/xrpld/app/misc/README.md` and the `passes()` comment
   to state the compiled 67/100 ratio, or remove the numeric claim and
   point at `SystemParameters.h` as the single source of truth.
3. F-03: Bound the command-line minimum quorum below by a fraction of
   the trusted set (or require an explicit unsafe flag plus a startup
   banner), and log it at error level when it lowers the computed quorum.
4. F-04: Add alerting on the quorum-disabled (SIZE_MAX) state and on
   quorum exceeding the trusted set; document the publisher-outage
   liveness behaviour for operators.
5. F-05: Replace the fetchRoot assert with a hard check that rejects a
   root whose recomputed hash differs, and consider rehash-on-load
   verification for the local node store (at least for roots).
6. F-06: Rename or document `SHAMap::isValid()` as a state check, not a
   content-integrity check, at its declaration.
