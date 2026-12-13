#!/usr/bin/env python3
"""Build or check the file:line inventory against a pinned postfiatd checkout.

Usage:
  build_inventory.py --pin /path/to/postfiatd-checkout          # regenerate
  build_inventory.py --pin /path/to/postfiatd-checkout --check  # verify only

Every entry names a path, an inclusive 1-based line range, and a keyword that
must appear inside that range. The excerpt text and its SHA-256 are vendored
into data/inventory.json so the pack can be checked offline; --check re-reads
the checkout and fails on any drift. Standard library only.
"""
import argparse
import hashlib
import json
import os
import sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"

# id, area, path, start, end, keyword, note
ENTRIES = [
    ("S-01", "shamap", "include/xrpl/protocol/HashPrefix.h", 60, 69, "innerNode",
     "Hash prefixes: txNode SND, leafNode MLN, innerNode MIN, ledgerMaster LWR."),
    ("S-02", "shamap", "include/xrpl/protocol/HashPrefix.h", 30, 36, "make_hash_prefix",
     "Prefix encoding: three ASCII bytes shifted into a uint32, low byte zero."),
    ("S-03", "shamap", "src/xrpld/shamap/detail/SHAMapInnerNode.cpp", 201, 215,
     "updateHash", "Inner node hash: sha512-half over MIN prefix + child hashes."),
    ("S-04", "shamap", "src/xrpld/shamap/detail/SHAMap.cpp", 890, 901, "getHash",
     "Root hash accessor; zero root triggers unshare and re-read."),
    ("S-05", "shamap", "src/xrpld/shamap/detail/SHAMap.cpp", 947, 980, "fetchRoot",
     "Root fetch by hash; root-hash equality is an XRPL_ASSERT (assert semantics)."),
    ("S-06", "shamap", "src/xrpld/shamap/detail/SHAMapSync.cpp", 862, 905,
     "verifyProofPath", "Proof-path verification; empty or >65-blob paths rejected."),
    ("S-07", "shamap", "src/xrpld/shamap/SHAMap.h", 630, 635, "isValid",
     "isValid() is state != Invalid; it is not a rehash of the tree."),
    ("S-08", "shamap", "src/xrpld/shamap/detail/SHAMap.cpp", 1034, 1047, "flushDirty",
     "flushDirty/unshare: modified nodes converted to shared, written to store."),
    ("S-09", "shamap", "src/xrpld/shamap/detail/SHAMapTreeNode.cpp", 146, 165,
     "makeFromPrefix", "Node reconstruction from stored prefix + supplied hash."),
    ("S-10", "shamap", "include/xrpl/beast/utility/instrumentation.h", 34, 42,
     "XRPL_ASSERT", "XRPL_ASSERT is assert-based; compiled out under NDEBUG."),
    ("L-01", "ledger", "include/xrpl/protocol/LedgerHeader.h", 41, 72, "accountHash",
     "Header fields: seq, hash, txHash, accountHash, parentHash, drops, flags."),
    ("L-02", "ledger", "src/libxrpl/protocol/LedgerHeader.cpp", 27, 42, "addRaw",
     "Header serialisation field order and widths."),
    ("L-03", "ledger", "src/xrpld/app/ledger/Ledger.cpp", 53, 70,
     "calculateLedgerHash", "Header hash: sha512-half, LWR prefix, fixed field order."),
    ("L-04", "ledger", "src/xrpld/app/ledger/Ledger.cpp", 356, 375, "setImmutable",
     "txHash/accountHash taken from map roots, then header hash computed."),
    ("L-05", "ledger", "src/xrpld/app/ledger/detail/BuildLedger.cpp", 68, 90,
     "flushDirty", "Build: apply txs, flush state/tx maps, setAccepted."),
    ("L-06", "ledger", "src/xrpld/app/ledger/Ledger.cpp", 251, 285, "fetchRoot",
     "Ledger construction fetches tx/state roots named by the header hashes."),
    ("L-07", "ledger", "src/xrpld/app/ledger/detail/InboundLedger.cpp", 822, 850,
     "hash mismatch", "Acquired header rejected when its hash != requested hash."),
    ("L-08", "ledger", "src/xrpld/app/ledger/detail/LedgerReplayMsgHandler.cpp",
     140, 160, "calculateLedgerHash",
     "Replay reply header rehashed and compared to the reply hash."),
    ("A-01", "amendment", "include/xrpl/protocol/SystemParameters.h", 76, 89,
     "postFixAmendmentMajorityCalcThreshold",
     "Ratios 204/256 pre-fix, 67/100 post-fix; majority time two weeks."),
    ("A-02", "amendment", "src/xrpld/app/misc/detail/AmendmentTable.cpp", 325, 342,
     "computeThreshold", "Threshold = max(1, floor(trusted * ratio))."),
    ("A-03", "amendment", "src/xrpld/app/misc/detail/AmendmentTable.cpp", 359, 377,
     "passes", "passes(): >= pre-fix or single validator, strict > post-fix."),
    ("A-04", "amendment", "src/xrpld/app/misc/detail/AmendmentTable.cpp", 847, 875,
     "doVoting", "Voting round entry: trusted validations and threshold logged."),
    ("A-05", "amendment", "src/xrpld/app/misc/detail/AmendmentTable.cpp", 900, 940,
     "majority held", "Majority gained/lost/held transitions; enable after majorityTime."),
    ("A-06", "amendment", "src/xrpld/app/misc/detail/AmendmentTable.cpp", 955, 992,
     "firstUnsupportedExpected_",
     "Unsupported amendment at majority: earliest expected enable time tracked."),
    ("A-07", "amendment", "src/xrpld/app/misc/AmendmentTable.h", 38, 82,
     "hasUnsupportedEnabled", "AmendmentTable interface: isEnabled, unsupported flag."),
    ("A-08", "amendment", "src/xrpld/app/misc/README.md", 63, 96, "80%",
     "In-tree amendment documentation still states an 80% approval rate."),
    ("V-01", "validator", "src/xrpld/app/misc/detail/ValidatorList.cpp", 1843, 1940,
     "calculateQuorum",
     "Quorum: 67% effective / 60% UNL floor; publisher outage disables quorum."),
    ("V-02", "validator", "src/xrpld/app/misc/detail/ValidatorList.cpp", 1374, 1420,
     "verify", "Publisher list verification: manifest, revocation, signature, shape."),
    ("V-03", "validator", "src/xrpld/app/misc/detail/ValidatorList.cpp", 2085, 2130,
     "quorum_ = calculateQuorum",
     "Trusted set rebuilt; quorum recomputed; zero validators locks down."),
    ("V-04", "validator", "src/xrpld/consensus/Validations.h", 620, 640, "add(",
     "Validation intake into the validations trie."),
    ("V-05", "validator", "src/xrpld/consensus/Validations.h", 839, 870,
     "getPreferred", "Preferred ledger by trusted-validator support."),
    ("V-06", "validator", "src/xrpld/consensus/Validations.h", 787, 835,
     "setUntrusted", "Trust changes retroactively mark stored validations untrusted."),
    ("V-07", "validator", "src/xrpld/app/misc/NegativeUNLVote.cpp", 33, 110,
     "doVoting", "Negative-UNL voting: pick one to disable, one to re-enable."),
    ("V-08", "validator", "src/xrpld/app/misc/ValidatorVoteTracker.cpp", 21, 42,
     "recordVote", "Exclusion vote recorded with validation hash as proof."),
    ("V-09", "validator", "src/xrpld/app/misc/ValidatorVoteTracker.cpp", 60, 90,
     "uniqueValidators", "Exclusion voting deduplicates by validator key."),
    ("V-10", "validator", "src/xrpld/app/misc/ValidatorExclusionManager.cpp",
     41, 70, "getExclusionChange",
     "Exclusion change source: configured plus remote list, one change at a time."),
]


def read_excerpt(pin, path, start, end):
    full = os.path.join(pin, path)
    with open(full, "r", encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    if start < 1 or end > len(lines) or start > end:
        raise SystemExit("range out of bounds: %s:%d-%d (file has %d lines)"
                         % (path, start, end, len(lines)))
    return "\n".join(lines[start - 1:end]) + "\n", len(lines)


def build(pin):
    out = []
    for eid, area, path, start, end, kw, note in ENTRIES:
        excerpt, total = read_excerpt(pin, path, start, end)
        if kw not in excerpt:
            raise SystemExit("keyword %r not in %s:%d-%d" % (kw, path, start, end))
        out.append({
            "id": eid, "area": area, "path": path, "start": start, "end": end,
            "file_lines": total, "keyword": kw, "note": note,
            "excerpt_sha256": hashlib.sha256(excerpt.encode()).hexdigest(),
            "excerpt": excerpt,
        })
        print("%s %s:%d-%d keyword=%r excerpt_sha256=%s"
              % (eid, path, start, end, kw, out[-1]["excerpt_sha256"]))
    return {"pin": PIN, "entries": out}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pin", required=True)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_path = os.path.join(root, "data", "inventory.json")
    built = build(args.pin)
    if args.check:
        with open(data_path) as f:
            vendored = json.load(f)
        if vendored != built:
            print("INVENTORY MISMATCH against vendored data/inventory.json")
            return 1
        print("inventory check OK: %d entries match pin %s"
              % (len(built["entries"]), PIN))
        return 0
    with open(data_path, "w") as f:
        json.dump(built, f, indent=2, sort_keys=True)
        f.write("\n")
    print("wrote data/inventory.json (%d entries)" % len(built["entries"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
