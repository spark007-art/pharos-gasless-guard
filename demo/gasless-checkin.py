#!/usr/bin/env python3
"""Check TargetedSponsor allowlist status for SparkGaslessDemo and, once
allowlisted, prove a gasless checkIn() with a type-0x53 sponsored tx.

Sender is Account C (zero ChallengeSponsor budget) so a success proves
TargetedSponsor sponsorship, not the A/B quota. Keys via step2.load_keys(),
never printed. Usage: gasless-checkin.py [check|broadcast]
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import coincurve
import step2

HERE = os.path.dirname(os.path.abspath(__file__))
TARGETED = "0x78e4F60a08118F57b63f063bAC296cC38a4adA66"
DEMO = "0x2e56ba79679f7876822bb93c0cdd46de83bbb23a"


def sponsored_target():
    r = step2.call(TARGETED, step2.sel("sponsoredTarget(address)") + step2.addr_word(DEMO))
    return "0x" + r[-40:]


def sign53_targeted(key, nonce, max_fee, gas_limit, to, data):
    fields = [step2.CHAIN, nonce, 0, max_fee, gas_limit, step2.hx(to), 0, data,
              [], step2.hx(TARGETED), b""]
    digest = step2.k256(b"\x53" + step2.rlp(fields))
    sig = coincurve.PrivateKey(key).sign_recoverable(digest, hasher=None)
    r = int.from_bytes(sig[:32], "big")
    s = int.from_bytes(sig[32:64], "big")
    raw = b"\x53" + step2.rlp(fields + [sig[64], r, s])
    return "0x" + raw.hex(), "0x" + step2.k256(raw).hex()


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "check"
    target = sponsored_target()
    allowlisted = int(target, 16) != 0
    print(json.dumps({"demo": DEMO, "sponsoredTarget": target,
                      "allowlisted": allowlisted}))
    if not allowlisted:
        print("NOT_ALLOWLISTED")
        return
    if mode != "broadcast":
        print("ALLOWLISTED (check mode, nothing sent)")
        return
    proof_path = os.path.join(HERE, "gasless-proof.json")
    if os.path.exists(proof_path):
        print("gasless proof already recorded; not sending again")
        print(open(proof_path).read())
        return
    sender = step2.ADDR["C"]
    can = step2.hx(step2.call(DEMO, step2.sel("canCheckIn(address)") + step2.addr_word(sender)))
    if int.from_bytes(can[:32], "big") != 1:
        sys.exit(f"canCheckIn(C) is false (cooldown/cap/paused), retryAt={int.from_bytes(can[32:64],'big')}")
    nonce = int(step2.rpc("eth_getTransactionCount", [sender, "latest"]), 16)
    balance_before = int(step2.rpc("eth_getBalance", [sender, "latest"]), 16)
    gas_price = int(step2.rpc("eth_gasPrice"), 16)
    data = step2.sel("checkIn()")
    try:
        est = int(step2.rpc("eth_estimateGas", [{
            "from": sender, "to": DEMO, "data": "0x" + data.hex(), "value": "0x0",
            "maxFeePerGas": hex(gas_price), "maxPriorityFeePerGas": "0x0",
            "payer": TARGETED, "payerData": "0x"}], "latest"), 16)
    except Exception as e:
        print(f"estimate failed ({e}); falling back to 200000")
        est = 166666
    gas_limit = est * 120 // 100
    print(f"sender C {sender} nonce {nonce} balance {balance_before} "
          f"estimate {est} gasLimit {gas_limit} maxFee {gas_price}")
    keys = step2.load_keys()
    raw, expected = sign53_targeted(keys["C"], nonce, gas_price, gas_limit, DEMO, data)
    sent = step2.rpc("eth_sendRawTransaction", [raw])
    print("tx", sent, "expected", expected)
    receipt = step2.wait_receipt(sent, timeout=180)
    if not receipt:
        sys.exit("no receipt before timeout; check explorer before retrying")
    balance_after = int(step2.rpc("eth_getBalance", [sender, "latest"]), 16)
    proof = {
        "contract": DEMO, "targetedSponsor": TARGETED, "sender": sender,
        "txHash": receipt["transactionHash"], "block": int(receipt["blockNumber"], 16),
        "status": int(receipt["status"], 16), "type": receipt.get("type"),
        "gasUsed": int(receipt["gasUsed"], 16),
        "effectiveGasPriceWei": int(receipt.get("effectiveGasPrice", "0x0"), 16),
        "payer": receipt.get("payer"),
        "senderBalanceBeforeWei": balance_before,
        "senderBalanceAfterWei": balance_after,
        "senderDeltaWei": balance_after - balance_before,
        "explorer": f"https://atlantic.pharosscan.xyz/tx/{receipt['transactionHash']}",
    }
    print(json.dumps(proof, indent=1))
    if proof["status"] == 1 and proof["senderDeltaWei"] == 0:
        with open(proof_path, "w") as f:
            json.dump(proof, f, indent=1)
        print("GASLESS_PROOF_OK")
    else:
        print("GASLESS_PROOF_NOT_CLEAN (not recorded)")


if __name__ == "__main__":
    main()
