#!/usr/bin/env python3
"""Pharos Gasless preflight guard / diagnostics / pool monitor (Track 2).

Reads Pharos Atlantic Testnet (chain ID 688689) over public JSON-RPC and
answers three questions other builders keep hitting:
  1. Are the sponsor pools and the assigned A/B/C accounts still funded?
  2. Who actually paid for a transaction, and how much?
  3. Will this transaction fail before it is even sent?

Read-only. This tool never signs, sends, or simulates a state-changing
transaction. It holds no private keys and reads no .env file.

Usage:
  python3 guard.py pool
  python3 guard.py receipt <txhash>
  python3 guard.py check --from <addr> --to <addr> [--value WEI] [--gas-limit N] [--data HEX]
  python3 guard.py snapshot

Requires: python3, standard library only. Set PHAROS_RPC to use a
different Atlantic endpoint (default: https://atlantic.dplabs-internal.com).

KNOWN LIMITS (honest, do not work around them):
  - The 8-field PaymentContext, the one-time activation mechanism, the
    sponsor contract ABIs and the official Quickstart are NOT public yet.
    This tool flags anything that depends on them as UNKNOWN instead of
    guessing. Update 2026-12-09: the 0x53 fee-attribution path IS now
    filled in for real — the receipt JSON carries a "payer" field (verified
    on three warmup receipts), read by `receipt` and `evidence.py`; the
    activation check remains UNKNOWN until the Quickstart arrives.
  - Quota numbers per account are unpublished, so the pool-depletion
    threshold below is a clearly-marked PLACEHOLDER, not a real quota.
  - A receipt alone cannot prove a sponsor paid for a type 0x53
    transaction; fee attribution needs sponsor quota / settlement
    records as well (per the challenge rules).
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

RPC_URL = os.environ.get("PHAROS_RPC", "https://atlantic.dplabs-internal.com")
CHAIN_ID = 688689
BASE = os.path.dirname(os.path.abspath(__file__))

FAUCET_SPONSOR = "0x0873E89858D3B08da1B7Bd63a8846a12FfdB1356"
TARGETED_SPONSOR = "0x78e4F60a08118F57b63f063bAC296cC38a4adA66"
ACCOUNT_A = "0x363B5FB560def98038d2450815be2216378453d4"
ACCOUNT_B = "0x8A0D753A2081EFC7bbB8a8b2391D37090d258b34"
ACCOUNT_C = "0xb5171Df8206182d3d426F8978154C379B1dc4277"
WARMUP_WALLET = "0xAD93B068D752C69e93ECCFCa292e1d761bcF8954"  # user EOA

# PLACEHOLDER threshold: real per-account quotas are unpublished until the
# Pharos Quickstart arrives. This number is a tripwire for "nearly empty",
# not a quota. Do not present it as a quota.
POOL_WARN_BELOW_PHRS = 0.01

WEI_PER_PHRS = 10 ** 18


def rpc(method, params=None):
    """Single JSON-RPC call with one retry on transient transport errors."""
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method,
                       "params": params or []}).encode()
    last_err = None
    for _ in range(2):
        try:
            req = urllib.request.Request(
                RPC_URL, data=body,
                headers={"Content-Type": "application/json",
                         "User-Agent": "pharos-gasless-guard/1.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                out = json.load(r)
            if "error" in out:
                raise RuntimeError(f"RPC error {method}: {out['error']}")
            return out["result"]
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last_err = e
    raise RuntimeError(f"RPC {method} failed after retry: {last_err}")


def rpc_batch(calls):
    """Batch JSON-RPC call. `calls` is a list of (id, method, params)."""
    body = json.dumps([{"jsonrpc": "2.0", "id": i, "method": m, "params": p}
                       for i, m, p in calls]).encode()
    last_err = None
    for _ in range(2):
        try:
            req = urllib.request.Request(
                RPC_URL, data=body,
                headers={"Content-Type": "application/json",
                         "User-Agent": "pharos-gasless-guard/1.0"})
            with urllib.request.urlopen(req, timeout=25) as r:
                out = json.load(r)
            return {str(item["id"]): item.get("result") for item in out}
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last_err = e
    raise RuntimeError(f"RPC batch failed after retry: {last_err}")


def wei_to_phrs(wei_hex):
    return int(wei_hex, 16) / WEI_PER_PHRS


def fmt_phrs(wei_hex):
    return f"{wei_to_phrs(wei_hex):.6f} PHRS"


def get_balances(addresses):
    """Return {address: (balance_wei_hex, nonce_hex)} for each address."""
    calls = []
    for i, a in enumerate(addresses):
        calls.append((f"b{i}", "eth_getBalance", [a, "latest"]))
        calls.append((f"n{i}", "eth_getTransactionCount", [a, "latest"]))
    res = rpc_batch(calls)
    out = {}
    for i, a in enumerate(addresses):
        out[a] = (res[f"b{i}"], res[f"n{i}"])
    return out


def cmd_pool(args):
    labels = [
        ("FaucetSponsor (warmup)", FAUCET_SPONSOR),
        ("TargetedSponsor (core)", TARGETED_SPONSOR),
        ("Account A (authorized)", ACCOUNT_A),
        ("Account B (authorized, control)", ACCOUNT_B),
        ("Account C (zero quota)", ACCOUNT_C),
        ("Warmup wallet (user EOA)", WARMUP_WALLET),
    ]
    balances = get_balances([a for _, a in labels])
    print(f"Pharos Atlantic (chain {CHAIN_ID}) — sponsor / account pool")
    print(f"RPC: {RPC_URL}")
    print(f"Depletion tripwire: below {POOL_WARN_BELOW_PHRS} PHRS "
          f"(PLACEHOLDER — real quotas unpublished until Quickstart)")
    print()
    warnings = []
    for label, addr in labels:
        bal_hex, nonce_hex = balances[addr]
        bal = wei_to_phrs(bal_hex)
        flag = ""
        if bal < POOL_WARN_BELOW_PHRS:
            flag = "  <-- LOW (below placeholder tripwire)"
            warnings.append(label)
        print(f"{label:32s} {addr}")
        print(f"  balance: {fmt_phrs(bal_hex)}   nonce: {int(nonce_hex, 16)}{flag}")
    print()
    if warnings:
        print(f"WARNING: {len(warnings)} address(es) below the placeholder "
              f"tripwire: {', '.join(warnings)}")
        print("This is a tripwire alert, NOT a quota reading — real quota "
              "numbers are still unpublished.")
    else:
        print("OK: no address is below the placeholder depletion tripwire.")
    return 0


def cmd_receipt(args):
    txhash = args.txhash
    if not (txhash.startswith("0x") and len(txhash) == 66):
        print(f"FAIL: '{txhash}' is not a 66-char 0x transaction hash", file=sys.stderr)
        return 2
    tx = rpc("eth_getTransactionByHash", [txhash])
    if tx is None:
        print(f"FAIL: transaction {txhash} not found on Atlantic", file=sys.stderr)
        return 1
    rc = rpc("eth_getTransactionReceipt", [txhash])
    if rc is None:
        print(f"Transaction {txhash} is pending (no receipt yet).")
        print(f"  from: {tx['from']}  to: {tx.get('to')}")
        print(f"  type: {tx.get('type')}  nonce: {int(tx['nonce'], 16)}")
        return 0
    tx_type = tx.get("type", "0x0")
    type_name = {"0x0": "0 legacy", "0x1": "1 access-list",
                 "0x2": "2 EIP-1559", "0x53": "0x53 (83) sponsored"}.get(
                     tx_type, f"{tx_type} (unknown)")
    gas_used = int(rc["gasUsed"], 16)
    # effectiveGasPrice is on the receipt for post-London txs; legacy txs
    # carry gasPrice on the transaction itself.
    price_hex = rc.get("effectiveGasPrice") or tx.get("gasPrice")
    fee_wei = gas_used * int(price_hex, 16) if price_hex else None
    print(f"Transaction {txhash}")
    print(f"  block:        {int(rc['blockNumber'], 16)}")
    print(f"  status:       {'SUCCESS (1)' if rc['status'] == '0x1' else 'FAILED (0)'}")
    print(f"  type:         {type_name}")
    print(f"  from:         {tx['from']}")
    print(f"  to:           {tx.get('to')}")
    print(f"  value:        {int(tx['value'], 16)} wei")
    print(f"  gasUsed:      {gas_used}")
    print(f"  gas price:    {int(price_hex, 16)} wei" if price_hex else "  gas price:    unknown")
    if fee_wei is not None:
        print(f"  total fee:    {fee_wei / WEI_PER_PHRS:.6f} PHRS")
    print()
    if tx_type == "0x53":
        print("Fee attribution: type 0x53 is a native sponsored transaction.")
        payer = rc.get("payer")
        if payer:
            name = {FAUCET_SPONSOR.lower(): "FaucetSponsor (warmup)",
                    TARGETED_SPONSOR.lower(): "TargetedSponsor (core)"}.get(
                        payer.lower(), "unknown sponsor")
            print(f"  Receipt payer field: {payer} ({name})")
            print("  The payer field is read directly from the receipt JSON")
            print("  returned by this RPC. It names the payer — but the field")
            print("  alone is not sufficient proof: corroborate it with the")
            print("  sponsor charge event in the receipt logs and the sponsor")
            print("  quota views before/after (challenge rule: vault-balance")
            print("  change alone is not sufficient evidence).")
        else:
            print("  No payer field on this receipt — treat payer as UNCONFIRMED.")
    else:
        print(f"Fee attribution: normal type {tx_type} transaction — "
              f"the sender ({tx['from']}) paid the fee.")
    return 0


def cmd_check(args):
    sender, target = args.from_addr, args.to
    value = int(args.value, 0)
    gas_limit = args.gas_limit
    data = args.data or "0x"
    if not data.startswith("0x"):
        print("FAIL: --data must be 0x-prefixed hex", file=sys.stderr)
        return 2
    try:
        bytes.fromhex(data[2:])
    except ValueError:
        print("FAIL: --data is not valid hex", file=sys.stderr)
        return 2

    chain_hex = rpc("eth_chainId", [])
    gas_price_hex = rpc("eth_gasPrice", [])
    block = rpc("eth_getBlockByNumber", ["latest", False])
    balance_hex = rpc("eth_getBalance", [sender, "latest"])
    nonce_hex = rpc("eth_getTransactionCount", [sender, "latest"])
    target_code = rpc("eth_getCode", [target, "latest"])

    chain_id = int(chain_hex, 16)
    gas_price = int(gas_price_hex, 16)
    block_gas_limit = int(block["gasLimit"], 16)
    balance = int(balance_hex, 16)
    nonce = int(nonce_hex, 16)
    max_fee = args.max_fee_per_gas or gas_price
    worst_case = gas_limit * max_fee + value

    def verdict(ok, note, warn=False):
        if ok:
            return ("PASS", note)
        return ("WARN" if warn else "FAIL", note)

    results = []
    results.append(verdict(
        chain_id == CHAIN_ID,
        f"chain id is {chain_id} (expected {CHAIN_ID})"))
    results.append(verdict(
        balance >= worst_case,
        f"sender balance {balance / WEI_PER_PHRS:.6f} PHRS vs worst-case cost "
        f"{worst_case / WEI_PER_PHRS:.6f} PHRS "
        f"(gasLimit {gas_limit} x {max_fee} wei + value {value} wei)"))
    results.append(verdict(
        gas_limit <= block_gas_limit,
        f"gas limit {gas_limit} vs block gas limit {block_gas_limit}"))
    results.append(verdict(
        gas_limit >= 21000,
        f"gas limit {gas_limit} covers the 21000 intrinsic minimum"))
    # Nonzero value is not an automatic failure — plain transfers carry
    # value — but the challenge treats an *unauthorized* nonzero value on a
    # sponsored call as a boundary case, so it is a WARN, not a PASS.
    results.append(verdict(
        value == 0,
        f"value is {value} wei — "
        f"{'zero, fine for a sponsored call' if value == 0 else 'NONZERO: the challenge treats an unauthorized nonzero value as a boundary case — confirm it is permitted before sending'}",
        warn=True))
    results.append(verdict(
        target_code not in ("0x", ""),
        f"target {target} has "
        f"{'deployed code (contract)' if target_code not in ('0x', '') else 'NO code (plain EOA or undeployed address) — sponsored calls in this challenge target contracts'}"))
    results.append(verdict(
        True,
        f"sender nonce is {nonce} (informational — include it when signing)"))

    print(f"Preflight check: {sender} -> {target}")
    print(f"RPC: {RPC_URL} | chain {chain_id} | block {int(block['number'], 16)}")
    print()
    failed = warned = 0
    for status, note in results:
        if status == "FAIL":
            failed += 1
        elif status == "WARN":
            warned += 1
        print(f"[{status}] {note}")
    print()
    if failed:
        print(f"RESULT: {failed} check(s) FAILED"
              f"{f' and {warned} warning(s)' if warned else ''} — do not send as-is.")
        return 1
    if warned:
        print(f"RESULT: all hard checks PASS with {warned} warning(s) — "
              f"review the warning(s) before sending.")
        return 0
    print("RESULT: all preflight checks PASS. (This does not guarantee the "
          "sponsor will approve a 0x53 request — sponsor policy and the "
          "unpublished PaymentContext fields decide that.)")
    return 0


def cmd_snapshot(args):
    labels = {
        "Account A": ACCOUNT_A,
        "Account B": ACCOUNT_B,
        "Account C": ACCOUNT_C,
        "Warmup wallet (user EOA)": WARMUP_WALLET,
        "FaucetSponsor": FAUCET_SPONSOR,
        "TargetedSponsor": TARGETED_SPONSOR,
    }
    balances = get_balances(list(labels.values()))
    now = datetime.now(timezone.utc)
    snap = {
        "tool": "pharos-gasless-guard snapshot",
        "network": "Pharos Atlantic Testnet",
        "chain_id": CHAIN_ID,
        "rpc": RPC_URL,
        "timestamp_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "block": None,
        "accounts": {},
    }
    try:
        snap["block"] = int(rpc("eth_blockNumber", []), 16)
    except Exception as e:  # noqa: BLE001 - snapshot must still be written
        snap["block_error"] = str(e)
    for label, addr in labels.items():
        bal_hex, nonce_hex = balances[addr]
        snap["accounts"][label] = {
            "address": addr,
            "balance_wei": str(int(bal_hex, 16)),
            "balance_phrs": wei_to_phrs(bal_hex),
            "nonce": int(nonce_hex, 16),
        }
    out_dir = os.path.join(BASE, "snapshots")
    os.makedirs(out_dir, exist_ok=True)
    fname = f"snapshot-{now.strftime('%Y%m%dT%H%M%SZ')}.json"
    path = os.path.join(out_dir, fname)
    with open(path, "w") as f:
        json.dump(snap, f, indent=2)
    print(f"Snapshot written: {path}")
    for label, acc in snap["accounts"].items():
        print(f"  {label:28s} {acc['balance_phrs']:.6f} PHRS  nonce {acc['nonce']}")
    print(f"  block: {snap.get('block')}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="guard.py",
        description="Pharos Gasless Track 2 — preflight guard / diagnostics / "
                    "pool monitor (read-only, Atlantic testnet).")
    p.add_argument("--rpc", default=None,
                   help="Atlantic RPC endpoint (default: PHAROS_RPC env or "
                        "https://atlantic.dplabs-internal.com)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("pool", help="Show sponsor + A/B/C balances with a "
                   "depletion tripwire (placeholder threshold).")
    rp = sub.add_parser("receipt", help="Parse a tx + receipt and show who paid.")
    rp.add_argument("txhash", help="0x transaction hash")
    ck = sub.add_parser("check", help="Preflight checks for a planned call.")
    ck.add_argument("--from", dest="from_addr", required=True,
                    help="Sender address")
    ck.add_argument("--to", required=True, help="Target address")
    ck.add_argument("--value", default="0", help="Value in wei (default 0)")
    ck.add_argument("--gas-limit", type=int, default=100000,
                    help="Gas limit to test (default 100000)")
    ck.add_argument("--data", default="0x", help="Calldata hex (default 0x)")
    ck.add_argument("--max-fee-per-gas", type=int, default=None,
                    help="Max fee per gas in wei (default: live gas price)")
    sub.add_parser("snapshot", help="Write a timestamped JSON snapshot of "
                   "balances/nonces into snapshots/.")

    args = p.parse_args(argv)
    if args.rpc:
        global RPC_URL  # noqa: PLW0603 - CLI override of the module default
        RPC_URL = args.rpc
    try:
        if args.cmd == "pool":
            return cmd_pool(args)
        if args.cmd == "receipt":
            return cmd_receipt(args)
        if args.cmd == "check":
            return cmd_check(args)
        if args.cmd == "snapshot":
            return cmd_snapshot(args)
    except RuntimeError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
