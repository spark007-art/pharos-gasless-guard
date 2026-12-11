#!/bin/sh
# verify.sh — reproduce the Track 2 guard checks against live Atlantic RPC.
# Read-only: no transactions are signed or sent, no keys are used.
# Requires: python3 (standard library only), network access to the RPC.
#
# What it runs:
#   1. pool     — sponsor + A/B/C balances with the depletion tripwire
#   2. snapshot — timestamped JSON snapshot into snapshots/
#   3. receipt  — parse a real, confirmed Atlantic transaction
#                 (block 34256207, legacy type 0x0; hash is permanent)
#   4. check    — preflight PASS case (Account A -> FaucetSponsor)
set -e
cd "$(dirname "$0")"

echo "=== 1. pool ==="
python3 guard.py pool
echo
echo "=== 2. snapshot ==="
python3 guard.py snapshot
echo
echo "=== 3. receipt (real tx, block 34256207) ==="
python3 guard.py receipt 0x152134be3a16fbaacd7b1e55ddc952d1c79a4f4574c99c30aa03dcb2190616dd
echo
echo "=== 4. check (Account A -> FaucetSponsor, expect PASS) ==="
python3 guard.py check --from 0x363B5FB560def98038d2450815be2216378453d4 --to 0x0873E89858D3B08da1B7Bd63a8846a12FfdB1356 --gas-limit 100000
echo
echo "ALL VERIFY CHECKS PASSED"
