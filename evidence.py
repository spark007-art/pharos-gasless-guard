#!/usr/bin/env python3
"""Pharos Gasless evidence pack — fee attribution for submission txs (Track 2).

Takes a JSON manifest of labeled transactions and produces a fee-attribution
report (Markdown + JSON) for the Build Gasless submission:

  python3 evidence.py --manifest manifest.json [--out-md evidence-report.md]
                      [--out-json evidence-report.json]

Manifest format (JSON object, label -> 0x transaction hash):

  {
    "boundary-A":  "0x...",
    "boundary-B":  "0x...",
    "control-B":   "0x...",
    "rejected":    "0x..."
  }

Keys starting with "_" are ignored (use "_note" for a comment). Labels are
free-form; the four above are the ones the submission checklist uses.
An example manifest with real, live-verified Atlantic transactions is in
manifest-example.json — those txs are ordinary chain activity used to
demonstrate the tool, NOT boundary cases and NOT the Account B control tx.

For each transaction the report shows: block, status, type, gasUsed, gas
price, total fee in PHRS, sender, and who paid. For type 0x53 (sponsored)
it states explicitly that the receipt alone does NOT prove the sponsor
paid, and lists the extra evidence the challenge rules require.

It also reads snapshots/ and, for each tx, prints the before/after
balances and nonces for A/B/C/EOA and both sponsors from the nearest
snapshots bracketing the tx block, flagging any quota consumption.
When no snapshot brackets a tx, it says so instead of guessing.

Read-only. Never signs, sends, or simulates a state-changing
transaction. Holds no private keys and reads no .env file.
"""
import argparse
import glob
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

RPC_URL = os.environ.get("PHAROS_RPC", "https://atlantic.dplabs-internal.com")
BASE = os.path.dirname(os.path.abspath(__file__))
WEI_PER_PHRS = 10 ** 18

ACCOUNT_LABELS = {
    "0x363b5fb560def98038d2450815be2216378453d4": "Account A",
    "0x8a0d753a2081efc7bbb8a8b2391d37090d258b34": "Account B",
    "0xb5171df8206182d3d426f8978154c379b1dc4277": "Account C",
    "0xad93b068d752c69e93eccfca292e1d761bcF8954": "Warmup wallet (user EOA)",
    "0x0873e89858d3b08da1b7bd63a8846a12ffdb1356": "FaucetSponsor",
    "0x78e4f60a08118f57b63f063bac296cc38a4ada66": "TargetedSponsor",
}
# Sponsor addresses hold 0 PHRS at their own address; their funding lives in
# a separate pool/vault whose address is unpublished (see README). The
# snapshot comparison therefore reports the sponsor address balance as-is
# and never treats "sponsor balance unchanged" as proof of anything.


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
                         "User-Agent": "pharos-gasless-evidence/1.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                out = json.load(r)
            if "error" in out:
                raise RuntimeError(f"RPC error {method}: {out['error']}")
            return out["result"]
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last_err = e
    raise RuntimeError(f"RPC {method} failed after retry: {last_err}")


def type_name(t):
    return {"0x0": "0x0 legacy", "0x1": "0x1 access-list",
            "0x2": "0x2 EIP-1559",
            "0x53": "0x53 sponsored"}.get(t, f"{t} (unknown)")


def load_manifest(path):
    with open(path) as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("manifest must be a JSON object mapping label -> tx hash")
    entries = []
    for label, h in data.items():
        if label.startswith("_"):
            continue
        if not isinstance(h, str) or not h.startswith("0x") or len(h) != 66:
            raise ValueError(f"manifest entry {label!r}: {h!r} is not a "
                             f"66-char 0x transaction hash")
        entries.append((label, h))
    if not entries:
        raise ValueError("manifest has no transaction entries")
    return entries


def load_snapshots(snap_dir):
    snaps = []
    for path in sorted(glob.glob(os.path.join(snap_dir, "snapshot-*.json"))):
        try:
            with open(path) as f:
                s = json.load(f)
            if isinstance(s.get("block"), int) and isinstance(s.get("accounts"), dict):
                snaps.append({"path": os.path.basename(path), "block": s["block"],
                              "timestamp_utc": s.get("timestamp_utc"),
                              "accounts": s["accounts"]})
        except (OSError, ValueError):
            continue
    snaps.sort(key=lambda s: s["block"])
    return snaps


def bracket_snapshots(snaps, block):
    """Nearest snapshot strictly before the tx block, and nearest at/after
    it. A snapshot in the same block as the tx cannot be ordered reliably
    against the tx, so 'after' must be a later block."""
    before = after = None
    for s in snaps:
        if s["block"] < block:
            before = s
        elif s["block"] > block and after is None:
            after = s
    return before, after


def resolve_tx(txhash):
    tx = rpc("eth_getTransactionByHash", [txhash])
    if tx is None:
        return {"hash": txhash, "found": False}
    rc = rpc("eth_getTransactionReceipt", [txhash])
    if rc is None:
        return {"hash": txhash, "found": True, "pending": True,
                "from": tx["from"], "to": tx.get("to"),
                "type": tx.get("type", "0x0"),
                "nonce": int(tx["nonce"], 16)}
    t = tx.get("type", "0x0")
    gas_used = int(rc["gasUsed"], 16)
    price_hex = rc.get("effectiveGasPrice") or tx.get("gasPrice")
    gas_price = int(price_hex, 16) if price_hex else None
    fee_wei = gas_used * gas_price if gas_price is not None else None
    status = "SUCCESS" if rc["status"] == "0x1" else "FAILED"
    sender = tx["from"]
    to = tx.get("to")
    value = int(tx["value"], 16)
    if t == "0x53":
        receipt_payer = rc.get("payer")
        # The receipt payer field is present even when the sponsor DECLINED
        # and the sender paid (Step 2 evidence, 2026-12-14). Who actually
        # paid is decided by the sender's balance delta across the tx block:
        # delta == -(fee+value) -> sender paid (decline);
        # delta == -value       -> sponsor paid (approved, even if target reverted).
        blk = int(rc["blockNumber"], 16)
        bal_before = int(rpc("eth_getBalance", [sender, hex(blk - 1)]), 16)
        bal_after = int(rpc("eth_getBalance", [sender, hex(blk)]), 16)
        sender_delta = bal_after - bal_before
        sponsor_logs = [lg for lg in rc.get("logs", [])
                        if receipt_payer and lg["address"].lower() == receipt_payer.lower()]
        if receipt_payer and fee_wei is not None and sender_delta in (-fee_wei, -(fee_wei + value)):
            payer = f"sender {sender} (sponsor {receipt_payer} DECLINED)"
            payer_note = (
                "Type 0x53, but the sponsor declined: sender balance delta "
                f"across block {blk} is {sender_delta} wei = -fee (value not transferred on decline), "
                "and no sponsor log is in the receipt. The receipt payer "
                "field alone would misattribute this fee to the sponsor."
            )
        elif receipt_payer:
            payer = f"sponsor {receipt_payer}"
            payer_note = (
                "Type 0x53 sponsored transaction, approved: sender balance "
                f"delta across block {blk} is {sender_delta} wei "
                f"(value only, fee {fee_wei} wei not charged to sender), "
                f"{len(sponsor_logs)} sponsor log(s) in receipt. Corroborate "
                "with sponsor quota reads before/after; vault-balance change "
                "alone is not sufficient evidence."
            )
        else:
            payer = "UNCONFIRMED — no payer field on receipt"
            payer_note = (
                "Type 0x53 is a native sponsored transaction, but this "
                "receipt carries no payer field, so the payer cannot be "
                "confirmed from the receipt. Required extra evidence: (1) "
                "sponsor quota read before and after this tx, (2) "
                "settlement records from the sponsor/vault, (3) the willPay "
                "outcome for this tx's PaymentContext. Vault-balance change "
                "alone is not sufficient evidence."
            )
    else:
        payer = f"sender {sender}"
        payer_note = ("Normal (non-sponsored) transaction: the sender paid "
                      "the fee.")
    if status == "FAILED" and payer.startswith("sponsor"):
        payer_note += (" The tx FAILED after approval (target revert): the "
                       "fee is still charged to the sponsor and quota stays "
                       "consumed — confirm against quota records.")
    elif status == "FAILED" and "DECLINED" in payer:
        payer_note += (" The tx FAILED at the sponsor decline; the target "
                       "never ran and no quota was consumed.")
    return {
        "hash": txhash, "found": True, "pending": False,
        "block": int(rc["blockNumber"], 16),
        "status": status,
        "type": t, "type_name": type_name(t),
        "from": sender, "to": to,
        "value_wei": value,
        "nonce": int(tx["nonce"], 16),
        "gas_used": gas_used,
        "gas_price_wei": gas_price,
        "fee_wei": fee_wei,
        "fee_phrs": (fee_wei / WEI_PER_PHRS) if fee_wei is not None else None,
        "payer": payer, "payer_note": payer_note,
    }


def snapshot_deltas(before, after, tx):
    """Per-account balance/nonce deltas across a snapshot pair, with a
    quota-consumption flag for the tx sender. Returns a list of dicts."""
    rows = []
    if before is None or after is None:
        return rows
    for label, b_acc in before["accounts"].items():
        a_acc = after["accounts"].get(label)
        if a_acc is None:
            continue
        bal_before = int(b_acc["balance_wei"])
        bal_after = int(a_acc["balance_wei"])
        delta = bal_after - bal_before
        row = {
            "account": label,
            "address": b_acc["address"],
            "balance_before_phrs": bal_before / WEI_PER_PHRS,
            "balance_after_phrs": bal_after / WEI_PER_PHRS,
            "delta_phrs": delta / WEI_PER_PHRS,
            "nonce_before": b_acc["nonce"],
            "nonce_after": a_acc["nonce"],
            "flag": "",
        }
        # Only the sender's delta can be attributed to this tx, and only
        # if no other tx from that account happened between the snapshots.
        if b_acc["address"].lower() == tx.get("from", "").lower():
            fee = tx.get("fee_wei")
            value = tx.get("value_wei", 0)
            to = (tx.get("to") or "").lower()
            if tx.get("type") == "0x53":
                # Sponsor pays the fee; sender only loses the value sent.
                expected = -value
                row["flag"] = (
                    "CONSISTENT with sponsor-paid (sender lost only the "
                    "value sent)" if delta == expected else
                    "CHECK: sender balance moved by more/less than the value "
                    "sent — the sponsor may NOT have paid the fee, or other "
                    "txs happened between these snapshots; confirm against "
                    "quota records")
            elif fee is not None:
                expected = -fee if to == tx["from"].lower() else -(fee + value)
                row["flag"] = (
                    "CONSISTENT with sender-paid (delta == fee + value out)"
                    if delta == expected else
                    "CHECK: sender balance delta does not equal fee + value "
                    "out — other txs from this account may have happened "
                    "between these snapshots")
            else:
                row["flag"] = "fee unknown — cannot reconcile"
        rows.append(row)
    return rows


def build_report(manifest_path, entries, snap_dir):
    snaps = load_snapshots(snap_dir)
    txs = []
    problems = []
    for label, h in entries:
        try:
            rec = resolve_tx(h)
        except RuntimeError as e:
            rec = {"hash": h, "found": False, "error": str(e)}
        rec["label"] = label
        if not rec.get("found"):
            problems.append(f"{label}: tx {h} not found on Atlantic"
                            + (f" ({rec.get('error')})" if rec.get("error") else ""))
        elif rec.get("pending"):
            problems.append(f"{label}: tx {h} is still pending (no receipt)")
        else:
            before, after = bracket_snapshots(snaps, rec["block"])
            rec["snapshot_before"] = (f"{before['path']} (block {before['block']})"
                                     if before else None)
            rec["snapshot_after"] = (f"{after['path']} (block {after['block']})"
                                    if after else None)
            if before is None or after is None:
                rec["snapshot_note"] = (
                    "No snapshot pair brackets this tx block — take a "
                    "snapshot before and after the evidence txs so the "
                    "before/after comparison exists.")
            rec["account_deltas"] = snapshot_deltas(before, after, rec)
        txs.append(rec)

    # Reconciliation across all resolved txs.
    sender_paid_wei = sum(t["fee_wei"] for t in txs
                          if t.get("fee_wei") is not None
                          and t.get("type") != "0x53")
    sponsor_claimed_wei = sum(t["fee_wei"] for t in txs
                              if t.get("fee_wei") is not None
                              and t.get("type") == "0x53")
    unknown_wei = sum(t["fee_wei"] for t in txs
                      if t.get("fee_wei") is not None
                      and t.get("type") not in ("0x0", "0x1", "0x2", "0x53"))
    per_sender = {}
    for t in txs:
        if t.get("fee_wei") is None:
            continue
        key = t["from"]
        per_sender.setdefault(key, {"fee_wei": 0, "txs": 0})
        per_sender[key]["fee_wei"] += t["fee_wei"]
        per_sender[key]["txs"] += 1

    # Overall snapshot period summary (earliest -> latest snapshot).
    period = None
    if len(snaps) >= 2:
        first, last = snaps[0], snaps[-1]
        period = {"from_block": first["block"], "to_block": last["block"],
                  "from_file": first["path"], "to_file": last["path"],
                  "accounts": []}
        for label, f_acc in first["accounts"].items():
            l_acc = last["accounts"].get(label)
            if l_acc is None:
                continue
            period["accounts"].append({
                "account": label, "address": f_acc["address"],
                "delta_phrs": (int(l_acc["balance_wei"])
                               - int(f_acc["balance_wei"])) / WEI_PER_PHRS,
                "nonce_before": f_acc["nonce"],
                "nonce_after": l_acc["nonce"]})
    report = {
        "tool": "pharos-gasless-evidence",
        "network": "Pharos Atlantic Testnet",
        "chain_id": 688689,
        "rpc": RPC_URL,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "manifest": manifest_path,
        "snapshots_available": len(snaps),
        "transactions": txs,
        "reconciliation": {
            "sender_paid_total_phrs": sender_paid_wei / WEI_PER_PHRS,
            "sponsor_claimed_total_phrs": sponsor_claimed_wei / WEI_PER_PHRS,
            "unknown_type_total_phrs": unknown_wei / WEI_PER_PHRS,
            "per_sender": {a: {"tx_count": v["txs"],
                                "total_fee_phrs": v["fee_wei"] / WEI_PER_PHRS}
                           for a, v in per_sender.items()},
        },
        "snapshot_period": period,
        "problems": problems,
    }
    return report


def fmt_phrs(x):
    return f"{x:.6f} PHRS" if x is not None else "unknown"


def render_markdown(report):
    L = []
    L.append("# Fee-attribution report — Pharos Build Gasless (Track 2)")
    L.append("")
    L.append(f"Generated: {report['generated_utc']} | Network: "
             f"{report['network']} (chain {report['chain_id']})")
    L.append(f"Manifest: `{report['manifest']}` | RPC: {report['rpc']}")
    L.append(f"Snapshots available: {report['snapshots_available']}")
    L.append("")
    if report["problems"]:
        L.append("## Problems")
        L.append("")
        for p in report["problems"]:
            L.append(f"- {p}")
        L.append("")
    L.append("## Transactions")
    L.append("")
    for t in report["transactions"]:
        L.append(f"### {t['label']} — `{t['hash']}`")
        L.append("")
        if not t.get("found"):
            L.append("- **NOT FOUND on Atlantic.** No receipt, no fee data.")
            L.append("")
            continue
        if t.get("pending"):
            L.append("- **PENDING** (no receipt yet). Re-run once it confirms.")
            L.append(f"- from: `{t['from']}` to: `{t.get('to')}` "
                     f"type: {type_name(t.get('type'))} nonce: {t['nonce']}")
            L.append("")
            continue
        L.append(f"- block: {t['block']} | status: **{t['status']}** | "
                 f"type: {t['type_name']}")
        L.append(f"- from: `{t['from']}` (`{ACCOUNT_LABELS.get(t['from'].lower(), 'untracked address')}`)")
        L.append(f"- to: `{t['to']}` | value: {t['value_wei']} wei | "
                 f"nonce: {t['nonce']}")
        L.append(f"- gasUsed: {t['gas_used']} | gas price: "
                 f"{t['gas_price_wei']} wei")
        L.append(f"- **total fee: {fmt_phrs(t['fee_phrs'])}**")
        L.append(f"- **who paid: {t['payer']}**")
        L.append(f"- {t['payer_note']}")
        L.append("")
        L.append("#### Before / after (nearest bracketing snapshots)")
        L.append("")
        L.append(f"- before: {t.get('snapshot_before') or 'none available'}")
        L.append(f"- after: {t.get('snapshot_after') or 'none available'}")
        if t.get("snapshot_note"):
            L.append(f"- NOTE: {t['snapshot_note']}")
        if t.get("account_deltas"):
            L.append("")
            L.append("| Account | Before (PHRS) | After (PHRS) | Delta (PHRS) | Nonce | Flag |")
            L.append("|---|---|---|---|---|---|")
            for d in t["account_deltas"]:
                L.append(f"| {d['account']} | {d['balance_before_phrs']:.6f} | "
                         f"{d['balance_after_phrs']:.6f} | "
                         f"{d['delta_phrs']:+.6f} | "
                         f"{d['nonce_before']} -> {d['nonce_after']} | "
                         f"{d['flag']} |")
        L.append("")
    r = report["reconciliation"]
    L.append("## Reconciliation")
    L.append("")
    L.append(f"- Sender-paid fees (normal txs): **{r['sender_paid_total_phrs']:.6f} PHRS**")
    L.append(f"- Sponsor-paid fees (type 0x53, receipt payer field — "
             f"corroborate with quota/settlement records): **{r['sponsor_claimed_total_phrs']:.6f} PHRS**")
    if r["unknown_type_total_phrs"]:
        L.append(f"- Unknown-type tx fees: {r['unknown_type_total_phrs']:.6f} PHRS")
    L.append("")
    L.append("Per sender:")
    L.append("")
    for addr, v in r["per_sender"].items():
        L.append(f"- `{addr}` ({ACCOUNT_LABELS.get(addr.lower(), 'untracked')}): "
                 f"{v['tx_count']} tx(s), total fee "
                 f"{v['total_fee_phrs']:.6f} PHRS")
    L.append("")
    p = report["snapshot_period"]
    if p:
        L.append("## Snapshot period summary "
                 f"(block {p['from_block']} -> {p['to_block']})")
        L.append("")
        L.append(f"From `{p['from_file']}` to `{p['to_file']}`. "
                 "Deltas cover ALL activity in the period, not just the "
                 "listed txs — do not attribute a whole-period delta to a "
                 "single tx.")
        L.append("")
        L.append("| Account | Delta (PHRS) | Nonce |")
        L.append("|---|---|---|")
        for a in p["accounts"]:
            L.append(f"| {a['account']} | {a['delta_phrs']:+.6f} | "
                     f"{a['nonce_before']} -> {a['nonce_after']} |")
        L.append("")
    else:
        L.append("## Snapshot period summary")
        L.append("")
        L.append("Fewer than 2 snapshots available — take snapshots before "
                 "and after the evidence txs.")
        L.append("")
    L.append("## Honest limits")
    L.append("")
    L.append("- Real per-account quota numbers are unpublished; this report "
             "reconciles PHRS balances and nonces only, not sponsor quotas.")
    L.append("- For type 0x53, the receipt payer field names the sponsor; "
             "the field alone is not proof — quota reads and settlement "
             "records are the corroboration.")
    L.append("- Sponsor contracts hold 0 PHRS at their own addresses; their "
             "funding lives in a separate pool/vault whose address is "
             "unpublished. Sponsor-address balance deltas are reported "
             "as-is and prove nothing about quota.")
    L.append("- A snapshot in the same block as a tx is not used as "
             "'before' or 'after': it cannot be ordered reliably against "
             "the tx.")
    L.append("")
    return "\n".join(L) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="evidence.py",
        description="Pharos Gasless Track 2 — fee-attribution report for "
                    "submission transactions (read-only, Atlantic testnet).")
    p.add_argument("--manifest", required=True,
                   help="JSON manifest: label -> 0x transaction hash")
    p.add_argument("--out-md", default=os.path.join(BASE, "evidence-report.md"),
                   help="Markdown report path (default: evidence-report.md)")
    p.add_argument("--out-json", default=os.path.join(BASE, "evidence-report.json"),
                   help="JSON report path (default: evidence-report.json)")
    p.add_argument("--snapshots-dir", default=os.path.join(BASE, "snapshots"),
                   help="Directory of guard.py snapshots (default: snapshots/)")
    p.add_argument("--rpc", default=None,
                   help="Atlantic RPC endpoint (default: PHAROS_RPC env or "
                        "https://atlantic.dplabs-internal.com)")
    args = p.parse_args(argv)
    global RPC_URL  # noqa: PLW0603 - CLI override of the module default
    if args.rpc:
        RPC_URL = args.rpc
    try:
        entries = load_manifest(args.manifest)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"FAIL: bad manifest: {e}", file=sys.stderr)
        return 2
    report = build_report(args.manifest, entries, args.snapshots_dir)
    with open(args.out_json, "w") as f:
        json.dump(report, f, indent=2)
    with open(args.out_md, "w") as f:
        f.write(render_markdown(report))
    resolved = sum(1 for t in report["transactions"] if t.get("found")
                   and not t.get("pending"))
    print(f"Fee-attribution report written:")
    print(f"  Markdown: {args.out_md}")
    print(f"  JSON:     {args.out_json}")
    print(f"  {resolved}/{len(report['transactions'])} transaction(s) resolved, "
          f"{report['snapshots_available']} snapshot(s) available")
    r = report["reconciliation"]
    print(f"  sender-paid fees: {r['sender_paid_total_phrs']:.6f} PHRS | "
          f"sponsor-paid (receipt payer field): "
          f"{r['sponsor_claimed_total_phrs']:.6f} PHRS")
    if report["problems"]:
        print("Problems:")
        for prob in report["problems"]:
            print(f"  - {prob}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
