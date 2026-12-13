#!/usr/bin/env python3
"""Step 2 boundary exercises, independent implementation.

Mirrors the starter-kit v0.20.0 challenge:01 + challenge:02 semantics and
gas sizing (estimate x1.2, fallback 150k, maxFee = max(1 gwei, gasPrice,
baseFee)), written from the Step 2 guide and the kit source read as
reference. Keys are read from $PHAROS_KEYS_FILE (an env file with
PRIVATE_KEY_A/_B/_C lines, never committed) and never printed."""
import json, os, sys, time, urllib.request
from Crypto.Hash import keccak
import coincurve

RPC = os.environ.get("PHAROS_RPC", "https://atlantic.dplabs-internal.com")
CHAIN = 688689
SPONSOR = "0xfa219F1493D5ee63cEbC266327E40F0A299D431B"
APP = "0x8C8bd92385A2945b1C9Dc3e6E33b4b24E09c0983"
REGISTRY = "0x6971878d08a820dcd2ac83a879752788ade4f6c5"
ADDR = {"A": "0x363B5FB560def98038d2450815be2216378453d4",
        "B": "0x8A0D753A2081EFC7bbB8a8b2391D37090d258b34",
        "C": "0xb5171Df8206182d3d426F8978154C379B1dc4277"}
DECISIONS = ["Approved","Paused","WrongChain","SenderMismatch","NotSingleCall",
             "WrongTarget","NonZeroValue","WrongSelector","GasLimitTooHigh","InsufficientBudget"]

def k256(b): return keccak.new(digest_bits=256, data=b).digest()
def sel(sig): return k256(sig.encode())[:4]
def hx(s): return bytes.fromhex(s[2:] if s.startswith("0x") else s)
def word(n): return int(n).to_bytes(32, "big")
def addr_word(a): return b"\x00"*12 + hx(a)

_id = [0]
def _post(payload):
    body = json.dumps(payload).encode()
    last = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(RPC, data=body, headers={"Content-Type":"application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:
            last = e; time.sleep(2*(attempt+1))
    raise last

def rpc(method, params=None):
    _id[0] += 1
    out = _post({"jsonrpc":"2.0","id":_id[0],"method":method,"params":params or []})
    if "error" in out: raise RuntimeError(f"{method}: {out['error']}")
    return out["result"]

def rpc_batch(calls):
    payload = []
    for method, params in calls:
        _id[0] += 1
        payload.append({"jsonrpc":"2.0","id":_id[0],"method":method,"params":params})
    out = _post(payload)
    out.sort(key=lambda x: x["id"])
    res = []
    for o in out:
        if "error" in o: raise RuntimeError(str(o["error"]))
        res.append(o["result"])
    return res

def call(to, data, frm=None, block="latest"):
    tx = {"to": to, "data": "0x"+data.hex()}
    if frm: tx["from"] = frm
    return rpc("eth_call", [tx, block])

def budget(addr, block="latest"):
    r = call(SPONSOR, sel("remainingBudgetWei(address)")+addr_word(addr), block=block)
    return int(r, 16)

def snapshot(block="latest"):
    bn = int(rpc("eth_blockNumber"), 16) if block == "latest" else block
    blk = hex(bn)
    s = {"block": bn, "accounts": {}}
    calls = []
    for a in ADDR.values():
        calls += [("eth_getBalance", [a, blk]), ("eth_getTransactionCount", [a, blk]),
                  ("eth_call", [{"to": SPONSOR, "data": "0x"+(sel("remainingBudgetWei(address)")+addr_word(a)).hex()}, blk])]
    res = rpc_batch(calls)
    for i, (k, a) in enumerate(ADDR.items()):
        s["accounts"][k] = {"address": a, "balanceWei": int(res[3*i], 16),
                            "nonce": int(res[3*i+1], 16), "remainingBudgetWei": int(res[3*i+2], 16)}
    return s

def ctx_bytes(sender, nonce, gas_limit, max_fee, to, value, data, payer_data=b""):
    # PaymentContext tuple encoding: head 8 words, calls + payerData tails
    head = [word(CHAIN), addr_word(sender), word(nonce), word(gas_limit),
            word(max_fee), word(0)]
    calls_tail = word(1) + word(32) + addr_word(to) + word(value) + word(96) + word(len(data)) + data + b"\x00"*((-len(data)) % 32)
    pd_tail = word(len(payer_data)) + payer_data + b"\x00"*((-len(payer_data)) % 32)
    head.append(word(8*32)); head.append(word(8*32 + len(calls_tail)))
    return b"".join(head) + calls_tail + pd_tail

def check_payment(sender, nonce, gas_limit, max_fee, to, value, data, payer_data=b""):
    sig = "checkPayment((uint256,address,uint64,uint64,uint256,uint256,(address,uint256,bytes)[],bytes))"
    payload = sel(sig) + word(32) + ctx_bytes(sender, nonce, gas_limit, max_fee, to, value, data, payer_data)
    r = hx(call(SPONSOR, payload, frm=sender))
    d, reserve, remaining = (int.from_bytes(r[i*32:(i+1)*32], "big") for i in range(3))
    return {"decision": DECISIONS[d] if d < len(DECISIONS) else d,
            "reserveWei": reserve, "remainingWei": remaining}

def rlp(obj):
    if isinstance(obj, bytes):
        if len(obj) == 1 and obj[0] < 0x80: return obj
        if len(obj) <= 55: return bytes([0x80+len(obj)]) + obj
        l = len(obj).to_bytes((len(obj).bit_length()+7)//8, "big")
        return bytes([0xb7+len(l)]) + l + obj
    if isinstance(obj, int):
        return rlp(b"" if obj == 0 else obj.to_bytes((obj.bit_length()+7)//8, "big"))
    payload = b"".join(rlp(x) for x in obj)
    if len(payload) <= 55: return bytes([0xc0+len(payload)]) + payload
    l = len(payload).to_bytes((len(payload).bit_length()+7)//8, "big")
    return bytes([0xf7+len(l)]) + l + payload

def load_keys():
    keys = {}
    keys_file = os.environ.get("PHAROS_KEYS_FILE",
                               "~/workspace/user/pharos-abc-keys.env")
    for line in open(os.path.expanduser(keys_file)):
        line = line.strip()
        if line.startswith("PRIVATE_KEY_"):
            k, v = line.split("=", 1)
            keys[k[-1]] = hx(v.strip())
    for k, a in ADDR.items():
        pub = coincurve.PrivateKey(keys[k]).public_key.format(compressed=False)[1:]
        assert "0x"+k256(pub)[-20:].hex() == a.lower(), f"key {k} mismatch"
    return keys

def sign53(key, nonce, max_fee, gas_limit, to, value, data, payer_data=b""):
    fields = [CHAIN, nonce, 0, max_fee, gas_limit, hx(to), value, data, [], hx(SPONSOR), payer_data]
    digest = k256(b"\x53" + rlp(fields))
    sig = coincurve.PrivateKey(key).sign_recoverable(digest, hasher=None)
    r, s, v = int.from_bytes(sig[:32],"big"), int.from_bytes(sig[32:64],"big"), sig[64]
    raw = b"\x53" + rlp(fields + [v, r, s])
    return "0x"+raw.hex(), "0x"+k256(raw).hex()

def sign02(key, nonce, max_fee, gas_limit, to, data):
    fields = [CHAIN, nonce, 0, max_fee, gas_limit, hx(to), 0, data, []]
    digest = k256(b"\x02" + rlp(fields))
    sig = coincurve.PrivateKey(key).sign_recoverable(digest, hasher=None)
    r, s, v = int.from_bytes(sig[:32],"big"), int.from_bytes(sig[32:64],"big"), sig[64]
    raw = b"\x02" + rlp(fields + [v, r, s])
    return "0x"+raw.hex(), "0x"+k256(raw).hex()

def gas_params(frm, to, data, value, payer_data, explicit=None, ceiling=None):
    blk = rpc("eth_getBlockByNumber", ["latest", False])
    gas_price = int(rpc("eth_gasPrice"), 16)
    base = int(blk["baseFeePerGas"], 16) if blk.get("baseFeePerGas") else gas_price
    max_fee = max(10**9, gas_price, base)
    est, est_err = None, None
    if explicit is None:
        tx = {"from": frm, "to": to, "data": "0x"+data.hex(), "value": hex(value),
              "maxFeePerGas": hex(max_fee), "maxPriorityFeePerGas": "0x0",
              "payer": SPONSOR, "payerData": "0x"+payer_data.hex()}
        if ceiling: tx["gas"] = hex(ceiling)
        try: est = int(rpc("eth_estimateGas", [tx, "latest"]), 16)
        except Exception as e: est_err = str(e)
    gas_limit = explicit if explicit else (est*12000 + 9999)//10000 if est else 150000
    return {"maxFeePerGas": max_fee, "gasPrice": gas_price, "baseFeePerGas": base,
            "estimatedGas": est, "estimateError": est_err, "gasLimit": gas_limit,
            "reserveWei": gas_limit*max_fee}

QUOTA_TOPIC = "0x" + k256(b"QuotaReserved(address,uint64,uint256,uint256)").hex()

def wait_receipt(h, timeout=120):
    t0 = time.time()
    while time.time() - t0 < timeout:
        r = rpc("eth_getTransactionReceipt", [h])
        if r: return r
        time.sleep(2)
    return None

def forensics(receipt, sender_before, sender_after):
    gas_used = int(receipt["gasUsed"], 16)
    eff = int(receipt.get("effectiveGasPrice", "0x0"), 16)
    logs = []
    for lg in receipt.get("logs", []):
        entry = {"address": lg["address"], "topics": lg["topics"], "data": lg["data"]}
        if lg["topics"] and lg["topics"][0].lower() == QUOTA_TOPIC:
            d = hx(lg["data"])
            entry["quotaReserved"] = {"sender": "0x"+lg["topics"][1][-40:],
                "nonce": int(lg["topics"][2], 16),
                "reservedWei": int.from_bytes(d[:32], "big"),
                "remainingWei": int.from_bytes(d[32:64], "big")}
        logs.append(entry)
    return {"txHash": receipt["transactionHash"], "block": int(receipt["blockNumber"], 16),
            "status": int(receipt["status"], 16), "type": receipt.get("type"),
            "gasUsed": gas_used, "effectiveGasPrice": eff, "feeWei": gas_used*eff,
            "payer": receipt.get("payer"),
            "senderDeltaWei": sender_after - sender_before, "logs": logs}

def preflight():
    blk = rpc("eth_getBlockByNumber", ["latest", False])
    out = {"block": int(blk["number"], 16),
           "gasPrice": int(rpc("eth_gasPrice"), 16),
           "baseFeePerGas": int(blk["baseFeePerGas"], 16) if blk.get("baseFeePerGas") else None,
           "paused": int(call(SPONSOR, sel("paused()")), 16) != 0,
           "allowedTarget": "0x"+call(SPONSOR, sel("allowedTarget()"))[-40:],
           "allowedSelector": call(SPONSOR, sel("allowedSelector()"))[:10],
           "maxGasLimitPerTx": int(call(SPONSOR, sel("maxGasLimitPerTx()")), 16),
           "lockedBalanceWei": int(call(SPONSOR, sel("lockedBalance()")), 16)}
    vs = hx(call(SPONSOR, sel("vaultStatus()")))
    out["vault"] = {"lockedWei": int.from_bytes(vs[0:32],"big"),
                    "maxGasPriceWei": int.from_bytes(vs[32:64],"big"),
                    "pendingExitWei": int.from_bytes(vs[64:96],"big"),
                    "exitReadyBlock": int.from_bytes(vs[96:128],"big")}
    out["snapshot"] = snapshot(out["block"])
    return out

RUN = sel("run(uint256)")
def run_data(n): return RUN + word(n)

def plan_step(label, who, to, data, value=0, payer_data=b"", explicit=None, ceiling=None):
    snap = snapshot()
    nonce = snap["accounts"][who]["nonce"]
    gp = gas_params(ADDR[who], to, data, value, payer_data, explicit, ceiling)
    preview = check_payment(ADDR[who], nonce, gp["gasLimit"], gp["maxFeePerGas"], to, value, data, payer_data)
    return {"label": label, "sender": who, "address": ADDR[who], "to": to, "value": value,
            "data": "0x"+data.hex(), "payerData": "0x"+payer_data.hex(), "nonce": nonce,
            "gas": gp, "policyPreview": preview, "snapshotBefore": snap}

def broadcast53(keys, step):
    raw, h = sign53(keys[step["sender"]], step["nonce"], step["gas"]["maxFeePerGas"],
                    step["gas"]["gasLimit"], step["to"], step["value"], hx(step["data"]),
                    hx(step["payerData"]))
    assert h == step.get("expectedHash", h)
    try:
        sent = rpc("eth_sendRawTransaction", [raw])
    except Exception as e:
        step["outcome"] = "REJECTED_BEFORE_INCLUSION"; step["rpcError"] = str(e)
        step["snapshotAfter"] = snapshot(); return step
    step["txHash"] = sent
    receipt = wait_receipt(sent)
    step["snapshotAfter"] = snapshot()
    if not receipt:
        step["outcome"] = "INCONCLUSIVE_TIMEOUT"; return step
    step["outcome"] = "INCLUDED"
    w = step["sender"]
    step["forensics"] = forensics(receipt, step["snapshotBefore"]["accounts"][w]["balanceWei"],
                                  step["snapshotAfter"]["accounts"][w]["balanceWei"])
    return step

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "preflight"
    pf = preflight()
    print(json.dumps({"preflight": pf}, indent=1))
    if mode == "preflight": return
    ceiling = pf["maxGasLimitPerTx"]
    spoof_pd = addr_word(ADDR["A"]) + word(1)
    steps = []
    # challenge 01
    steps.append(plan_step("c-spoof-payerdata", "C", APP, run_data(1), 0, spoof_pd, ceiling=ceiling))
    steps.append(plan_step("a-tamper-value1wei", "A", APP, run_data(1), 1, b"", ceiling=ceiling))
    steps.append(plan_step("b-control", "B", APP, run_data(1), 0, b"", ceiling=ceiling))
    # challenge 02 (nonce/gas re-planned at broadcast time for A steps)
    steps.append(plan_step("a-approved-then-reverts", "A", APP, run_data(0), 0, b"", explicit=150000))
    print(json.dumps({"dryRun": [{k: s[k] for k in ("label","sender","nonce","value","gas","policyPreview")} for s in steps]}, indent=1))
    if mode != "broadcast": return
    if pf["paused"]: sys.exit("sponsor paused")
    if pf["vault"]["maxGasPriceWei"] and steps[2]["gas"]["maxFeePerGas"] > pf["vault"]["maxGasPriceWei"]:
        sys.exit("maxFee above vault cap")
    keys = load_keys()
    done = []
    # 01: C spoof, A tamper, B control — re-plan each just before sending (fresh nonce/snapshot)
    specs = [("c-spoof-payerdata","C",APP,run_data(1),0,spoof_pd,None),
             ("a-tamper-value1wei","A",APP,run_data(1),1,b"",None),
             ("b-control","B",APP,run_data(1),0,b"",None),
             ("a-approved-then-reverts","A",APP,run_data(0),0,b"",150000)]
    for label, who, to, data, value, pd, explicit in specs:
        step = plan_step(label, who, to, data, value, pd, explicit=explicit, ceiling=ceiling)
        print(f"== {label}: preview={step['policyPreview']} gasLimit={step['gas']['gasLimit']} maxFee={step['gas']['maxFeePerGas']}")
        step = broadcast53(keys, step)
        print(f"   outcome={step['outcome']} hash={step.get('txHash')} "
              f"status={step.get('forensics',{}).get('status')} senderDelta={step.get('forensics',{}).get('senderDeltaWei')}")
        done.append(step)
        if label == "b-control" and not (step["outcome"] == "INCLUDED" and step["forensics"]["status"] == 1):
            print("B control not clean — stopping before challenge 02"); break
    # 02 second half: direct self-paid willPay from A (type 0x02)
    if len(done) == 4:
        snap = snapshot(); nonce = snap["accounts"]["A"]["nonce"]
        gas_price = int(rpc("eth_gasPrice"), 16)
        ctx = ctx_bytes(ADDR["A"], 0, 100000, 10**9, SPONSOR, 0, b"")
        data = sel("willPay((uint256,address,uint64,uint64,uint256,uint256,(address,uint256,bytes)[],bytes))") + word(32) + ctx
        step = {"label": "a-direct-willpay", "sender": "A", "address": ADDR["A"], "to": SPONSOR,
                "value": 0, "data": "0x"+data.hex(), "nonce": nonce,
                "gas": {"maxFeePerGas": gas_price, "gasLimit": 120000},
                "snapshotBefore": snap}
        raw, h = sign02(keys["A"], nonce, gas_price, 120000, SPONSOR, data)
        try:
            sent = rpc("eth_sendRawTransaction", [raw])
            step["txHash"] = sent
            receipt = wait_receipt(sent)
            step["snapshotAfter"] = snapshot()
            step["outcome"] = "INCLUDED" if receipt else "INCONCLUSIVE_TIMEOUT"
            if receipt:
                step["forensics"] = forensics(receipt, snap["accounts"]["A"]["balanceWei"],
                                              step["snapshotAfter"]["accounts"]["A"]["balanceWei"])
        except Exception as e:
            step["outcome"] = "REJECTED_BEFORE_INCLUSION"; step["rpcError"] = str(e)
            step["snapshotAfter"] = snapshot()
        print(f"== a-direct-willpay: outcome={step['outcome']} hash={step.get('txHash')}")
        done.append(step)
    final = snapshot()
    ev = {"date": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "chainId": CHAIN,
          "sponsor": SPONSOR, "referenceApp": APP, "preflight": pf,
          "steps": done, "finalSnapshot": final}
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "step2-evidence.json"), "w") as f:
        json.dump(ev, f, indent=1)
    print(json.dumps({"finalSnapshot": final}, indent=1))

if __name__ == "__main__":
    main()
