# Source inventory — postfiatd ledger integrity and governance

Pinned revision: `0085a1ff885d6a446369cf73a4430f75af22be55` (2026-10-10). 36 entries across SHAMap, ledger header/commitment, amendment voting, and validator governance. Each excerpt is vendored verbatim in `data/inventory.json` with its SHA-256; `scripts/build_inventory.py --pin <checkout> --check` re-verifies every range against a checkout, and `outputs/fresh_clone_transcript.log` records that check against a fresh clone of the pin.

| ID | Area | Location | Lines in file | What it establishes | Excerpt SHA-256 |
|---|---|---|---|---|---|
| S-01 | shamap | `include/xrpl/protocol/HashPrefix.h:60-69` | 106 | Hash prefixes: txNode SND, leafNode MLN, innerNode MIN, ledgerMaster LWR. | `58c3e76bcc1d88ede33af68d103a9445935262e28ffcb1c40088e43b2181092b` |
| S-02 | shamap | `include/xrpl/protocol/HashPrefix.h:30-36` | 106 | Prefix encoding: three ASCII bytes shifted into a uint32, low byte zero. | `a346c26a0b3e3dee79988b932a92da3109ec6106bcafc7ede5015bea7aa9ca64` |
| S-03 | shamap | `src/xrpld/shamap/detail/SHAMapInnerNode.cpp:201-215` | 486 | Inner node hash: sha512-half over MIN prefix + child hashes. | `3655a391840f248ab2e93f1f764e281a4d0a150910ef1cdbc10a2290c832055c` |
| S-04 | shamap | `src/xrpld/shamap/detail/SHAMap.cpp:890-901` | 1263 | Root hash accessor; zero root triggers unshare and re-read. | `16290061600c2ace3996d6e34f5b25ca8653ad39f6df65614b57d9fc550dd33f` |
| S-05 | shamap | `src/xrpld/shamap/detail/SHAMap.cpp:947-980` | 1263 | Root fetch by hash; root-hash equality is an XRPL_ASSERT (assert semantics). | `2322f5ed1c9cca3a2a500ff904c504e72115bb77022ef9980d8c80de9718e488` |
| S-06 | shamap | `src/xrpld/shamap/detail/SHAMapSync.cpp:862-905` | 907 | Proof-path verification; empty or >65-blob paths rejected. | `251fc04d045105458d5b2c7c07fa0b1e0204143fe53dd85020dc2c373f80985d` |
| S-07 | shamap | `src/xrpld/shamap/SHAMap.h:630-635` | 770 | isValid() is state != Invalid; it is not a rehash of the tree. | `d146ab782107e480776d59bc23b3ba5781bf6c2985b3c76e86689359fb48b142` |
| S-08 | shamap | `src/xrpld/shamap/detail/SHAMap.cpp:1034-1047` | 1263 | flushDirty/unshare: modified nodes converted to shared, written to store. | `5fa35a43a3d24a0d40be133e86ac097ffa767bf9b1b84e7c5648932c03f9c3e5` |
| S-09 | shamap | `src/xrpld/shamap/detail/SHAMapTreeNode.cpp:146-165` | 187 | Node reconstruction from stored prefix + supplied hash. | `68ee181365ca551fc22bae5677b181246f787f29656912b5a0e12b9a90e0376c` |
| S-10 | shamap | `include/xrpl/beast/utility/instrumentation.h:34-42` | 75 | XRPL_ASSERT is assert-based; compiled out under NDEBUG. | `4efc3933330ca699e11f00dc81fe2d1858e227c3c35f2460a83a38ed3cea43ef` |
| L-01 | ledger | `include/xrpl/protocol/LedgerHeader.h:41-72` | 103 | Header fields: seq, hash, txHash, accountHash, parentHash, drops, flags. | `34c23dcb205ebf56d2f21221a3979584e4be6751982e73504ab4e91878f70deb` |
| L-02 | ledger | `src/libxrpl/protocol/LedgerHeader.cpp:27-42` | 74 | Header serialisation field order and widths. | `d08974b728f78c0869afcc4e67f7701e20f9e6cc8cde91ff82e07fc674a0a06c` |
| L-03 | ledger | `src/xrpld/app/ledger/Ledger.cpp:53-70` | 1166 | Header hash: sha512-half, LWR prefix, fixed field order. | `f5c7efe9a9ff7b91878c7f70be8761f4911d14ca765dd8c6e522c970feccf1b7` |
| L-04 | ledger | `src/xrpld/app/ledger/Ledger.cpp:356-375` | 1166 | txHash/accountHash taken from map roots, then header hash computed. | `53ed7b9743cbccc4aed2150c20fc487997bf256edcbf0a9555520fa0da7fe678` |
| L-05 | ledger | `src/xrpld/app/ledger/detail/BuildLedger.cpp:68-90` | 250 | Build: apply txs, flush state/tx maps, setAccepted. | `fecf3d51119285a8ee665c3b6e43984d43c1c91c393477790520e0779300394d` |
| L-06 | ledger | `src/xrpld/app/ledger/Ledger.cpp:251-285` | 1166 | Ledger construction fetches tx/state roots named by the header hashes. | `0761f07dd561d284f8eaa91522a84581963ed3e14b62c295c91188546c19b963` |
| L-07 | ledger | `src/xrpld/app/ledger/detail/InboundLedger.cpp:822-850` | 1356 | Acquired header rejected when its hash != requested hash. | `8b45c433d279d7d3b84ff85b2741c9a57670a97ee2fe4fd6e0883dc0ad21d3f3` |
| L-08 | ledger | `src/xrpld/app/ledger/detail/LedgerReplayMsgHandler.cpp:140-160` | 346 | Replay reply header rehashed and compared to the reply hash. | `cab0149d7b45833c441f78c99af06b93b793b23f932c5fe033a00d6e7f33465e` |
| A-01 | amendment | `include/xrpl/protocol/SystemParameters.h:76-89` | 95 | Ratios 204/256 pre-fix, 67/100 post-fix; majority time two weeks. | `3bd47910a81b9b45eee888942c31b19d5941bee0cbc82c272bfaca4425823f5b` |
| A-02 | amendment | `src/xrpld/app/misc/detail/AmendmentTable.cpp:325-342` | 1084 | Threshold = max(1, floor(trusted * ratio)). | `564cd3e67fd83bccd7b69cde54bab82c514d5477a2ac607ad45070d14614ec47` |
| A-03 | amendment | `src/xrpld/app/misc/detail/AmendmentTable.cpp:359-377` | 1084 | passes(): >= pre-fix or single validator, strict > post-fix. | `eeeda17aad174f041617c2a75f43bc1cdb4dea95104464de6b00251e0c622441` |
| A-04 | amendment | `src/xrpld/app/misc/detail/AmendmentTable.cpp:847-875` | 1084 | Voting round entry: trusted validations and threshold logged. | `bffe0bc4fe61586d705d86c1400bfdcfdc2d14fdaa2e97d117de8e3316d2922b` |
| A-05 | amendment | `src/xrpld/app/misc/detail/AmendmentTable.cpp:900-940` | 1084 | Majority gained/lost/held transitions; enable after majorityTime. | `3e9dc93f6cfb5d50ae3a5f3fd51166a63b973f17fc3e76f4f1078319a067be17` |
| A-06 | amendment | `src/xrpld/app/misc/detail/AmendmentTable.cpp:955-992` | 1084 | Unsupported amendment at majority: earliest expected enable time tracked. | `b3fcc186025de9d8102442c4c9a52cc26b0a88aa80105083a854194851202f7c` |
| A-07 | amendment | `src/xrpld/app/misc/AmendmentTable.h:38-82` | 201 | AmendmentTable interface: isEnabled, unsupported flag. | `818a75c50172e549c03110e4467436b90721c14a44f362081666a373ff054aa7` |
| A-08 | amendment | `src/xrpld/app/misc/README.md:63-96` | 155 | In-tree amendment documentation still states an 80% approval rate. | `25db5acc8f6c8c8a8d0174087b42db270987ce631cfe1be2663655c0ea3b05a3` |
| V-01 | validator | `src/xrpld/app/misc/detail/ValidatorList.cpp:1843-1940` | 2193 | Quorum: 67% effective / 60% UNL floor; publisher outage disables quorum. | `26b4e349efc2e23368ef2c223753f162068b93669dde7ff8d85eb3b6a0540fd7` |
| V-02 | validator | `src/xrpld/app/misc/detail/ValidatorList.cpp:1374-1420` | 2193 | Publisher list verification: manifest, revocation, signature, shape. | `630d7c1d684c4ce31168a0d9829f804b4d1d01b4f0d2ae87ac049f8491dd04a1` |
| V-03 | validator | `src/xrpld/app/misc/detail/ValidatorList.cpp:2085-2130` | 2193 | Trusted set rebuilt; quorum recomputed; zero validators locks down. | `8bc17956f3452d62d533849c04661a9bc8b809db06a7edfcd2f9c42f96b5cd28` |
| V-04 | validator | `src/xrpld/consensus/Validations.h:620-640` | 1179 | Validation intake into the validations trie. | `a54f71f12fd4859753862ac221a29a1adc03110302c8f517c4e2dba1d9465211` |
| V-05 | validator | `src/xrpld/consensus/Validations.h:839-870` | 1179 | Preferred ledger by trusted-validator support. | `0d928ff73b5090d4434cf45586b15cb06cc725ee91b8f5f06c902b6a4820a93d` |
| V-06 | validator | `src/xrpld/consensus/Validations.h:787-835` | 1179 | Trust changes retroactively mark stored validations untrusted. | `859c566e7a66eb4e4bacb6491eab7e8070355e77ac86e6145ba8307f10805884` |
| V-07 | validator | `src/xrpld/app/misc/NegativeUNLVote.cpp:33-110` | 357 | Negative-UNL voting: pick one to disable, one to re-enable. | `fbebe339e344be4c3b783d1a2d4ca48e7216d9eb0fcd825fd02e0d29b86683c2` |
| V-08 | validator | `src/xrpld/app/misc/ValidatorVoteTracker.cpp:21-42` | 165 | Exclusion vote recorded with validation hash as proof. | `335b30c37dd3ab5d8b295e2d7a2f2bf5b359e57eafbe79ac3c12d0c2a3403c17` |
| V-09 | validator | `src/xrpld/app/misc/ValidatorVoteTracker.cpp:60-90` | 165 | Exclusion voting deduplicates by validator key. | `e97207c54199c5ff5c3a31cf9a88b5bdb071c8a1bfbdc272854d96fb32adbdd0` |
| V-10 | validator | `src/xrpld/app/misc/ValidatorExclusionManager.cpp:41-70` | 347 | Exclusion change source: configured plus remote list, one change at a time. | `faf5729441d8e14f581e6b4678c9e305bf09ac67338415ab421883169abba9c2` |

Line numbers are 1-based and inclusive, read from a local checkout of the pin and cross-checked against a fresh clone (see `outputs/fresh_clone_transcript.log`).
