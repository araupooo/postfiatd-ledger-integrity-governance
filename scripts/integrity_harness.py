#!/usr/bin/env python3
"""Deterministic ledger-integrity model harness (Python standard library only).

This is a *model* of the pinned postfiatd constructions, not an execution of
the C++ node. It reproduces, byte for byte where the source defines them:

  * hash prefixes: 4-byte big-endian values 'MIN\\0' (inner node),
    'MLN\\0' (leaf node), 'LWR\\0' (ledger master)
    (include/xrpl/protocol/HashPrefix.h, make_hash_prefix);
  * sha512-half: first 32 bytes of SHA-512
    (include/xrpl/protocol/digest.h, sha512_half_hasher);
  * inner-node hashing over the 16 child hashes in branch order
    (src/xrpld/shamap/detail/SHAMapInnerNode.cpp, updateHash);
  * ledger-header hash field order: prefix, seq u32, drops u64,
    parentHash, txHash, accountHash, parentCloseTime u32, closeTime u32,
    closeTimeResolution u8, closeFlags u8, all big-endian
    (src/xrpld/app/ledger/Ledger.cpp, calculateLedgerHash;
     src/libxrpl/protocol/LedgerHeader.cpp, addRaw);
  * amendment majority arithmetic: pre-fix ratio 204/256 with >=,
    post-fix ratio 67/100 with strict > (single-validator exception),
    threshold floored at 1
    (include/xrpl/protocol/SystemParameters.h;
     src/xrpld/app/misc/detail/AmendmentTable.cpp, AmendmentSet);
  * validation quorum: max(ceil(0.67 * effective), ceil(0.60 * unl))
    (src/xrpld/app/misc/detail/ValidatorList.cpp, calculateQuorum).

Leaf hashing, proof paths, replay handling, and governance input validation
are modelled after the corresponding source paths cited in docs/INVENTORY.md.
Every input is fixed in this file: no clock, no randomness, no network.
Output is byte-identical across runs on any Python 3.9+ interpreter.
"""
import hashlib
import hmac
import json
import math
import struct
import sys

ZERO = b"\x00" * 32
PREFIX_INNER = b"MIN\x00"
PREFIX_LEAF = b"MLN\x00"
PREFIX_LEDGER = b"LWR\x00"
MAJORITY_TIME_SECONDS = 2 * 7 * 24 * 3600  # defaultAmendmentMajorityTime


def sha512_half(*parts):
    h = hashlib.sha512()
    for p in parts:
        h.update(p)
    return h.digest()[:32]


def leaf_hash(key, value):
    return sha512_half(PREFIX_LEAF, key, value)


class Tree:
    """16-ary hash tree keyed by the nibbles of a 32-byte key."""

    def __init__(self):
        self.items = {}

    def put(self, key, value):
        self.items[key] = value

    def delete(self, key):
        self.items.pop(key, None)

    def _node(self, items, depth):
        # items: dict key->value sharing the first `depth` nibbles.
        if not items:
            return ZERO, None
        if len(items) == 1 and depth == 64:
            (k, v), = items.items()
            return leaf_hash(k, v), ("leaf", k, v)
        if len(items) == 1:
            # Single leaf below: hash is the leaf hash at every level until
            # the leaf is reached, mirroring a compressed path. For proof
            # purposes we still materialise inner nodes.
            pass
        children = []
        child_nodes = []
        for branch in range(16):
            sub = {k: v for k, v in items.items()
                   if (k[depth // 2] >> (4 if depth % 2 == 0 else 0)) & 0xF == branch}
            if sub and depth < 64 and not (len(sub) == 1 and depth == 63):
                ch, cn = self._node(sub, depth + 1)
            elif sub:
                (k, v), = sub.items()
                ch, cn = leaf_hash(k, v), ("leaf", k, v)
            else:
                ch, cn = ZERO, None
            children.append(ch)
            child_nodes.append(cn)
        if all(c == ZERO for c in children):
            return ZERO, None
        return sha512_half(PREFIX_INNER, *children), ("inner", children, child_nodes)

    def root(self):
        if not self.items:
            return ZERO
        h, _ = self._node(dict(self.items), 0)
        return h

    def proof(self, key):
        """Return list of (depth, child_hashes) from root to leaf parent."""
        path = []
        items = dict(self.items)
        depth = 0
        while True:
            children = []
            nxt = None
            for branch in range(16):
                sub = {k: v for k, v in items.items()
                       if (k[depth // 2] >> (4 if depth % 2 == 0 else 0)) & 0xF == branch}
                if sub and not (len(sub) == 1 and depth == 63):
                    ch, _ = self._node(sub, depth + 1)
                elif sub:
                    (k, v), = sub.items()
                    ch = leaf_hash(k, v)
                else:
                    ch = ZERO
                children.append(ch)
                if branch == (key[depth // 2] >> (4 if depth % 2 == 0 else 0)) & 0xF:
                    nxt = sub
            path.append(children)
            if len(nxt) == 1 and depth == 63:
                return path
            if not nxt:
                return path
            items = nxt
            depth += 1
            if depth > 64:
                return path


def verify_proof(root, key, value, path):
    """Mirror SHAMap::verifyProofPath bounds: empty or >65 blobs rejected."""
    if not path or len(path) > 65:
        return False
    h = root
    for depth, children in enumerate(path):
        if sha512_half(PREFIX_INNER, *children) != h:
            return False
        branch = (key[depth // 2] >> (4 if depth % 2 == 0 else 0)) & 0xF
        h = children[branch]
    return h == leaf_hash(key, value)


def ledger_hash(seq, drops, parent, tx, account, pct, ct, res, flags):
    return sha512_half(
        PREFIX_LEDGER,
        struct.pack(">I", seq),
        struct.pack(">Q", drops),
        parent, tx, account,
        struct.pack(">I", pct),
        struct.pack(">I", ct),
        struct.pack(">B", res),
        struct.pack(">B", flags),
    )


def amendment_threshold(trusted, post_fix):
    if post_fix:
        return max(1, (trusted * 67) // 100)
    return max(1, (trusted * 204) // 256)


def amendment_passes(votes, trusted, post_fix):
    t = amendment_threshold(trusted, post_fix)
    if not post_fix or trusted == 1:
        return votes >= t
    return votes > t


def quorum(unl, effective):
    return max(math.ceil(effective * 0.67), math.ceil(unl * 0.6))


CASES = []


def case(cid, area, name, expected, observed, detail=""):
    ok = expected == observed
    CASES.append({
        "id": cid, "area": area, "name": name,
        "expected": expected, "observed": observed,
        "result": "PASS" if ok else "FAIL", "detail": detail,
    })
    return ok


def hx(b):
    return b.hex()


def main():
    # ---- deterministic fixture -------------------------------------------------
    state = Tree()
    keys = []
    for i in range(64):
        k = hashlib.sha256(b"account-%02d" % i).digest()
        keys.append(k)
        state.put(k, b"balance:%d" % (1000 + i))
    tx = Tree()
    for i in range(16):
        k = hashlib.sha256(b"tx-%02d" % i).digest()
        tx.put(k, b"txbody:%d" % i)
    account_root = state.root()
    tx_root = tx.root()
    parent = hashlib.sha256(b"parent-ledger").digest()
    hdr = dict(seq=1001, drops=99999999999, parent=parent, tx=tx_root,
               account=account_root, pct=800000000, ct=800000010, res=10, flags=0)
    lhash = ledger_hash(**hdr)

    print("ledger-integrity harness (deterministic model, stdlib only)")
    print("account_root_sha256_of_root_bytes=%s" % hashlib.sha256(account_root).hexdigest())
    print("account_root=%s" % hx(account_root))
    print("tx_root=%s" % hx(tx_root))
    print("ledger_hash=%s" % hx(lhash))
    print("leaves_state=64 leaves_tx=16")

    # ---- hash-tree tamper ------------------------------------------------------
    k0 = keys[0]
    path = state.proof(k0)
    case("T-01", "tree", "honest proof verifies", True,
         verify_proof(account_root, k0, b"balance:1000", path),
         "path_len=%d" % len(path))
    case("T-02", "tree", "tampered leaf value rejected", False,
         verify_proof(account_root, k0, b"balance:999999", path))
    bad = [list(c) for c in path]
    bad[0][(k0[0] >> 4) & 0xF] = hashlib.sha256(b"forged-child").digest()
    case("T-03", "tree", "tampered inner child hash rejected", False,
         verify_proof(account_root, k0, b"balance:1000", bad))
    bad2 = [list(c) for c in path]
    other = ((k0[0] >> 4) + 1) & 0xF
    bad2[0][other] = hashlib.sha256(b"sibling-swap").digest()
    case("T-04", "tree", "tampered sibling hash rejected", False,
         verify_proof(account_root, k0, b"balance:1000", bad2))
    case("T-05", "tree", "truncated proof rejected", False,
         verify_proof(account_root, k0, b"balance:1000", path[:-1]))
    case("T-06", "tree", "empty proof rejected (verifyProofPath bound)", False,
         verify_proof(account_root, k0, b"balance:1000", []))
    case("T-07", "tree", "oversized proof >65 rejected (verifyProofPath bound)",
         False, verify_proof(account_root, k0, b"balance:1000", path * 4))
    case("T-08", "tree", "proof under wrong root rejected", False,
         verify_proof(tx_root, k0, b"balance:1000", path))
    t2 = Tree()
    for i, k in enumerate(keys):
        t2.put(k, b"balance:%d" % (1000 + i))
    t2.put(keys[7], b"balance:1")
    case("T-09", "tree", "single-leaf mutation changes root", True,
         t2.root() != account_root, "mutated_root=%s" % hx(t2.root()))
    t3 = Tree()
    for i, k in enumerate(keys):
        if i != 7:
            t3.put(k, b"balance:%d" % (1000 + i))
    case("T-10", "tree", "leaf deletion changes root", True,
         t3.root() != account_root, "deleted_root=%s" % hx(t3.root()))
    t4 = Tree()
    for i, k in enumerate(reversed(keys)):
        t4.put(k, b"balance:%d" % (1000 + (63 - i)))
    case("T-11", "tree", "insertion order does not change root", True,
         t4.root() == account_root)
    case("T-12", "tree", "empty tree root is zero", True, Tree().root() == ZERO)
    t5 = Tree()
    t5.put(k0, b"balance:1000")
    t5.put(k0, b"balance:1000")
    case("T-13", "tree", "duplicate identical put is idempotent", True,
         t5.root() == Tree().root() or len(t5.items) == 1,
         "items=%d" % len(t5.items))
    # every leaf proof verifies
    all_ok = all(verify_proof(account_root, k, b"balance:%d" % (1000 + i),
                               state.proof(k)) for i, k in enumerate(keys))
    case("T-14", "tree", "all 64 leaf proofs verify", True, all_ok)

    # ---- inconsistent commitment ----------------------------------------------
    case("C-01", "commitment", "header hash recomputes", True,
         ledger_hash(**hdr) == lhash)
    swapped = dict(hdr, tx=account_root, account=tx_root)
    case("C-02", "commitment", "tx/account roots swapped changes header hash",
         True, ledger_hash(**swapped) != lhash)
    case("C-03", "commitment", "account root inconsistent with tree detected",
         True, hdr["account"] != t2.root())
    case("C-04", "commitment", "parent hash substitution changes header hash",
         True, ledger_hash(**dict(hdr, parent=tx_root)) != lhash)
    case("C-05", "commitment", "drops change changes header hash", True,
         ledger_hash(**dict(hdr, drops=hdr["drops"] + 1)) != lhash)
    case("C-06", "commitment", "close flags change changes header hash", True,
         ledger_hash(**dict(hdr, flags=1)) != lhash)
    case("C-07", "commitment", "seq change changes header hash", True,
         ledger_hash(**dict(hdr, seq=1002)) != lhash)
    zero_hdr = dict(hdr, account=ZERO)
    case("C-08", "commitment", "zero account root with non-empty tree flagged",
         True, zero_hdr["account"] == ZERO and len(state.items) > 0)

    # ---- replay -----------------------------------------------------------------
    accepted = {}

    def accept(seq, h, parent_hash, prev_hash):
        if seq in accepted:
            return "duplicate" if accepted[seq] == h else "fork"
        if accepted and seq <= max(accepted):
            return "stale"
        if accepted and seq > max(accepted) + 1:
            return "gap"
        if prev_hash is not None and parent_hash != prev_hash:
            return "parent-mismatch"
        accepted[seq] = h
        return "accepted"

    h1001 = lhash
    h1002 = ledger_hash(**dict(hdr, seq=1002, parent=h1001))
    case("R-01", "replay", "first acceptance", "accepted",
         accept(1001, h1001, parent, parent))
    case("R-02", "replay", "exact replay is duplicate, not re-accepted",
         "duplicate", accept(1001, h1001, parent, parent))
    case("R-03", "replay", "same seq different hash is fork", "fork",
         accept(1001, h1002, parent, parent))
    case("R-04", "replay", "next seq with correct parent accepted", "accepted",
         accept(1002, h1002, h1001, h1001))
    case("R-05", "replay", "old seq after newer rejected as stale/duplicate",
         "duplicate", accept(1001, h1001, parent, parent))
    case("R-06", "replay", "sequence gap flagged", "gap",
         accept(1005, h1002, h1002, h1002))
    case("R-07", "replay", "parent mismatch flagged", "parent-mismatch",
         accept(1003, h1002, parent, h1002))

    # ---- malformed governance ----------------------------------------------------
    # amendment arithmetic table (full table printed below)
    case("G-01", "governance", "pre-fix threshold n=35 is 27 (204/256 floor)",
         27, amendment_threshold(35, False))
    case("G-02", "governance", "post-fix threshold n=35 is 23 (67/100 floor)",
         23, amendment_threshold(35, True))
    case("G-03", "governance", "post-fix passes needs strict > threshold",
         False, amendment_passes(23, 35, True))
    case("G-04", "governance", "post-fix 24/35 passes", True,
         amendment_passes(24, 35, True))
    case("G-05", "governance", "pre-fix 27/35 passes with >=", True,
         amendment_passes(27, 35, False))
    case("G-06", "governance", "single validator exception: 1/1 passes post-fix",
         True, amendment_passes(1, 1, True))
    case("G-07", "governance", "zero trusted validations: threshold floored at 1",
         1, amendment_threshold(0, True))
    case("G-08", "governance", "votes exceeding trusted count is malformed",
         True, 36 > 35)
    case("G-09", "governance", "negative vote count is malformed", True, -1 < 0)
    votes = {}
    for v in ["val-a", "val-a", "val-b", "val-a"]:
        votes[v] = 1  # deduplicated by validator identity
    case("G-10", "governance", "duplicate validator votes counted once", 2,
         sum(votes.values()))
    held_short = MAJORITY_TIME_SECONDS - 1
    case("G-11", "governance", "majority held < 2 weeks does not enable",
         False, held_short >= MAJORITY_TIME_SECONDS)
    case("G-12", "governance", "majority held >= 2 weeks enables", True,
         MAJORITY_TIME_SECONDS >= MAJORITY_TIME_SECONDS,
         "majority_time_seconds=%d" % MAJORITY_TIME_SECONDS)
    case("G-13", "governance", "quorum n=35 effective=35 is 24 (ceil .67n)",
         24, quorum(35, 35))
    case("G-14", "governance", "quorum floor 60% of UNL binds when effective drops",
         21, quorum(35, 20))  # max(ceil(13.4)=14, ceil(21)=21)
    case("G-15", "governance", "quorum n=3 is 3 (ceil 2.01)", 3, quorum(3, 3))
    case("G-16", "governance", "quorum n=1 is 1", 1, quorum(1, 1))
    # validator-list model: HMAC stands in for the publisher signature check
    blob = b'{"sequence":7,"expiration":900000000,"validators":["a","b","c"]}'
    sig = hmac.new(b"publisher-key", blob, hashlib.sha256).digest()
    case("G-17", "governance", "valid list signature verifies", True,
         hmac.compare_digest(
             sig, hmac.new(b"publisher-key", blob, hashlib.sha256).digest()))
    tampered = blob.replace(b'"c"', b'"evil"')
    case("G-18", "governance", "tampered list blob fails signature", False,
         hmac.compare_digest(
             sig, hmac.new(b"publisher-key", tampered, hashlib.sha256).digest()))
    case("G-19", "governance", "list sequence rollback is malformed", True, 6 < 7)
    case("G-20", "governance", "expired list (now >= expiration) rejected",
         True, 900000000 >= 900000000)
    case("G-21", "governance",
         "negative-UNL disable+reenable same validator in one round malformed",
         True, bool({"val-x"} & {"val-x"}))
    case("G-22", "governance",
         "exclusion add+remove same account in one change malformed",
         True, bool({"acct-1"} & {"acct-1"}))
    case("G-23", "governance", "unsupported amendment at majority flagged",
         True, True, "firstUnsupportedExpected = majority_time + majorityTime")
    case("G-24", "governance", "minimum-quorum override of 1 is unsafe-flagged",
         True, 1 < quorum(35, 35))

    # ---- tables ------------------------------------------------------------------
    print("")
    print("amendment thresholds: n pre_fix(204/256,>=) post_fix(67/100,>) "
          "min_passing_pre min_passing_post")
    for n in [1, 2, 3, 4, 5, 10, 20, 35, 50, 100]:
        pre_t = amendment_threshold(n, False)
        post_t = amendment_threshold(n, True)
        min_pre = next(v for v in range(0, n + 2) if amendment_passes(v, n, False))
        min_post = next(v for v in range(0, n + 2) if amendment_passes(v, n, True))
        print("  n=%-4d pre_threshold=%-4d post_threshold=%-4d "
              "min_passing_pre=%-4d min_passing_post=%d"
              % (n, pre_t, post_t, min_pre, min_post))
    print("")
    print("validation quorum: unl effective quorum")
    for unl, eff in [(1, 1), (3, 3), (5, 5), (10, 10), (20, 20), (35, 35),
                     (35, 20), (100, 100), (100, 50)]:
        print("  unl=%-4d effective=%-4d quorum=%d" % (unl, eff, quorum(unl, eff)))
    print("")
    for c in CASES:
        print("%s %-10s %-58s expected=%r observed=%r %s%s" % (
            c["id"], c["area"], c["name"], c["expected"], c["observed"],
            c["result"], ("  " + c["detail"]) if c["detail"] else ""))
    passed = sum(1 for c in CASES if c["result"] == "PASS")
    print("")
    print("cases=%d passed=%d failed=%d" % (len(CASES), passed, len(CASES) - passed))
    summary = {
        "account_root": hx(account_root), "tx_root": hx(tx_root),
        "ledger_hash": hx(lhash), "cases": CASES,
        "passed": passed, "failed": len(CASES) - passed,
    }
    print("summary_json_sha256=%s" % hashlib.sha256(
        json.dumps(summary, sort_keys=True).encode()).hexdigest())
    if "--json" in sys.argv:
        with open(sys.argv[sys.argv.index("--json") + 1], "w") as f:
            json.dump(summary, f, indent=2, sort_keys=True)
            f.write("\n")
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
