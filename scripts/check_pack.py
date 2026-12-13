#!/usr/bin/env python3
"""Offline pack consistency check (standard library only, no network).

Verifies: vendored excerpt hashes, findings/claims cross-references,
harness results, required files, and absence of credential-shaped strings.
With --pin, also verifies every excerpt against a pinned checkout.
"""
import argparse
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"
REQUIRED = [
    "README.md", "SHA256SUMS", "reproduce.sh", "verify_digests.sh",
    ".github/workflows/ci.yml",
    "docs/INVENTORY.md", "docs/FINDINGS.md", "docs/CLAIMS.md",
    "docs/REPRODUCTION.md", "docs/SOURCES.md", "docs/REMEDIATION.md",
    "data/inventory.json", "data/findings.json", "data/claims.json",
    "scripts/build_inventory.py", "scripts/integrity_harness.py",
    "scripts/check_pack.py",
    "outputs/harness.log", "outputs/harness.json",
    "outputs/inventory_check.log", "outputs/negative_search.log",
    "outputs/environment.txt", "outputs/fresh_clone_transcript.log",
]
FORBIDDEN = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\bseed phrase\b", re.I),
    re.compile(r"/home/[a-z]"),
]


def load(rel):
    with open(os.path.join(ROOT, rel)) as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pin")
    args = ap.parse_args()
    errors = []

    for rel in REQUIRED:
        if not os.path.isfile(os.path.join(ROOT, rel)):
            errors.append("missing required file: " + rel)

    inv = load("data/inventory.json")
    if inv["pin"] != PIN:
        errors.append("inventory pin mismatch")
    ids = set()
    for e in inv["entries"]:
        ids.add(e["id"])
        digest = hashlib.sha256(e["excerpt"].encode()).hexdigest()
        if digest != e["excerpt_sha256"]:
            errors.append("excerpt hash mismatch: " + e["id"])
        if e["keyword"] not in e["excerpt"]:
            errors.append("keyword missing from excerpt: " + e["id"])
        if args.pin:
            with open(os.path.join(args.pin, e["path"]),
                      encoding="utf-8", errors="replace") as f:
                lines = f.read().splitlines()
            live = "\n".join(lines[e["start"] - 1:e["end"]]) + "\n"
            if live != e["excerpt"]:
                errors.append("excerpt drift vs pin: " + e["id"])
    print("inventory entries=%d areas=%s" % (
        len(inv["entries"]),
        ",".join(sorted({e["area"] for e in inv["entries"]}))))

    harness = load("outputs/harness.json")
    case_ids = {c["id"] for c in harness["cases"]}
    if harness["failed"] != 0 or harness["passed"] != len(harness["cases"]):
        errors.append("harness not fully passing")
    print("harness cases=%d passed=%d failed=%d" % (
        len(harness["cases"]), harness["passed"], harness["failed"]))
    print("account_root=%s" % harness["account_root"])
    print("ledger_hash=%s" % harness["ledger_hash"])

    findings = load("data/findings.json")["findings"]
    sev = {}
    for f in findings:
        sev[f["severity"]] = sev.get(f["severity"], 0) + 1
        for ref in f["evidence"]:
            if ref not in ids:
                errors.append("finding %s cites unknown inventory %s"
                              % (f["id"], ref))
        for ref in f["harness"]:
            if ref not in case_ids:
                errors.append("finding %s cites unknown harness case %s"
                              % (f["id"], ref))
    print("findings=%d severities=%s" % (len(findings), json.dumps(sev, sort_keys=True)))

    claims = load("data/claims.json")["claims"]
    labels = {}
    for c in claims:
        labels[c["label"]] = labels.get(c["label"], 0) + 1
    if labels.get("UNSUPPORTED", 0) == 0:
        errors.append("claim index has no UNSUPPORTED rows")
    print("claims=%d labels=%s" % (len(claims), json.dumps(labels, sort_keys=True)))

    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__")]
        for name in filenames:
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, ROOT)
            if rel in ("scripts/check_pack.py",):
                continue
            with open(path, "rb") as f:
                text = f.read().decode("utf-8", "replace")
            for pat in FORBIDDEN:
                if pat.search(text):
                    errors.append("forbidden pattern %s in %s" % (pat.pattern, rel))

    if errors:
        for e in errors:
            print("ERROR: " + e)
        return 1
    print("CHECK OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
