# Findings — severity ranked

Pinned revision: `0085a1ff885d6a446369cf73a4430f75af22be55`. Severity is assessed for the code as pinned; F-01 is conditional on value-bearing (mainnet) use, which the source comment itself flags. Evidence IDs refer to `docs/INVENTORY.md`; harness IDs refer to `outputs/harness.log`.

## F-01 [HIGH] Validation quorum and amendment majority are 67%, not 80%

- Condition: mainnet use
- Evidence: V-01, A-01, A-02, A-03
- Harness: G-02, G-04, G-13

calculateQuorum uses ceil(0.67*effective) with a 60%-of-UNL floor and its own comment states the fork uses 67% for devnet/testnet and should revert to 80% for mainnet. The post-fix amendment ratio is likewise 67/100. At n=35, quorum is 24 and an amendment passes at 24 votes, versus 27-28 under the pre-fix 204/256 rule. If this pin is ever run as a value-bearing mainnet without reverting both constants, Byzantine-fault and UNL-overlap margins are materially smaller than the documented 80% design.

## F-02 [MEDIUM] In-tree documentation still states 80% amendment approval

- Condition: always
- Evidence: A-08, A-03, A-01
- Harness: G-01, G-02

src/xrpld/app/misc/README.md states an 80% approval rate three times and the passes() comment explains the strict-greater-than change in 80% terms, while the compiled post-fix ratio is 67/100. Operators reading the documentation will overestimate the activation threshold by roughly 13 percentage points.

## F-03 [MEDIUM] Command-line minimum quorum overrides the computed quorum entirely

- Condition: operator configuration
- Evidence: V-01
- Harness: G-24

If minimumQuorum is set above zero, calculateQuorum returns it verbatim after a warning log; the code itself calls this potentially unsafe. A value of 1 makes a single trusted validation sufficient regardless of UNL size, with no lower bound tied to the trusted set.

## F-04 [MEDIUM] Publisher unavailability disables quorum (fail-closed liveness halt)

- Condition: publisher outage
- Evidence: V-01, V-03
- Harness: G-14

When unavailable publishers reach the error threshold, calculateQuorum returns SIZE_MAX, so no ledger can be validated until lists recover; updateTrusted likewise locks down (setUNLBlocked) at zero trusted validators. This is fail-closed for safety but converts a publisher outage into a full validation halt, and quorum_ can exceed the trusted set size with only a warning.

## F-05 [LOW] Fetched root hash equality is assert-only; stored nodes are trusted by supplied hash

- Condition: local store corruption
- Evidence: S-05, S-09, S-10
- Harness: T-03, T-04

fetchRoot checks root_->getHash()==hash only via XRPL_ASSERT, which is assert-based and compiled out under NDEBUG. Nodes reconstructed from the local store or sync filter carry the hash they were fetched by (makeFromPrefix). A corrupted local node store is therefore not rehashed on fetch; integrity rests on the store and on later proof/walk checks, not on fetch-time verification.

## F-06 [LOW] SHAMap::isValid() is a state flag, not an integrity rehash

- Condition: always
- Evidence: S-07
- Harness: T-01, C-03

isValid() returns state != Invalid. Callers treating it as cryptographic validation of tree contents would be mistaken; content integrity comes from root-hash comparison against the header commitment (L-03/L-04) and proof-path verification (S-06).

## F-07 [INFO] Header commitment binds both roots, parent, seq, drops and close fields

- Condition: always
- Evidence: L-01, L-02, L-03, L-04, L-07, L-08
- Harness: C-01, C-02, C-04, C-05, C-06, C-07

calculateLedgerHash commits to seq, drops, parentHash, txHash, accountHash, parentCloseTime, closeTime, resolution and flags under the LWR prefix; acquired and replayed headers are rehashed and compared before acceptance. The model harness confirms each field change changes the header hash and root swaps are detectable.

## F-08 [INFO] Governance inputs are deduplicated and signature-checked in source

- Condition: always
- Evidence: V-02, V-06, V-08, V-09, A-06
- Harness: G-10, G-17, G-18, G-23

Publisher lists require an unrevoked manifest and a valid signature over the blob before shape checks; trust changes retroactively untrust stored validations; exclusion votes deduplicate by validator key and carry the validation hash as proof; unsupported amendments reaching majority are tracked with an earliest expected enable time.
