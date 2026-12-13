#!/usr/bin/env bash
# Offline reproduction: digest verification, deterministic harness run twice
# (byte-identical, and identical to the vendored log), pack consistency.
# Standard library only; no network. Writes outputs/reproduce_selfcheck.log
# (excluded from SHA256SUMS by design).
set -euo pipefail
cd "$(dirname "$0")"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
{
  echo "reproduce selfcheck"
  bash verify_digests.sh
  python3 scripts/integrity_harness.py --json "$tmp/harness1.json" > "$tmp/harness1.log"
  python3 scripts/integrity_harness.py --json "$tmp/harness2.json" > "$tmp/harness2.log"
  cmp "$tmp/harness1.log" "$tmp/harness2.log"
  cmp "$tmp/harness1.json" "$tmp/harness2.json"
  cmp "$tmp/harness1.log" outputs/harness.log
  cmp "$tmp/harness1.json" outputs/harness.json
  echo "harness runs byte-identical and match vendored outputs"
  echo "harness_log_sha256=$(sha256sum outputs/harness.log | cut -d' ' -f1)"
  echo "harness_json_sha256=$(sha256sum outputs/harness.json | cut -d' ' -f1)"
  python3 scripts/check_pack.py
  echo "REPRODUCE OK"
} | tee outputs/reproduce_selfcheck.log
