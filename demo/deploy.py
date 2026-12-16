#!/usr/bin/env python3
"""Deploy SparkGaslessDemo to Pharos Atlantic Testnet (chain 688689).

Self-paid type-0x02 deployment from challenge Account A (the experiment
wallet; B stays clean). Keys are read from $PHAROS_KEYS_FILE via
step2.load_keys() and never printed. Writes demo/deployment.json.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import coincurve
import step2

HERE = os.path.dirname(os.path.abspath(__file__))


def sign_deploy(key, nonce, max_fee, gas_limit, data):
    fields = [step2.CHAIN, nonce, 0, max_fee, gas_limit, b"", 0, data, []]
    digest = step2.k256(b"\x02" + step2.rlp(fields))
    sig = coincurve.PrivateKey(key).sign_recoverable(digest, hasher=None)
    r = int.from_bytes(sig[:32], "big")
    s = int.from_bytes(sig[32:64], "big")
    v = sig[64]
    raw = b"\x02" + step2.rlp(fields + [v, r, s])
    return "0x" + raw.hex(), "0x" + step2.k256(raw).hex()


def main():
    artifact = json.load(open(os.path.join(HERE, "artifact.json")))
    data = step2.hx(artifact["bytecode"])
    sender = step2.ADDR["A"]
    nonce = int(step2.rpc("eth_getTransactionCount", [sender, "latest"]), 16)
    balance = int(step2.rpc("eth_getBalance", [sender, "latest"]), 16)
    gas_price = int(step2.rpc("eth_gasPrice"), 16)
    est = int(step2.rpc("eth_estimateGas",
                        [{"from": sender, "data": artifact["bytecode"]}, "latest"]), 16)
    gas_limit = est * 120 // 100
    max_fee = gas_price
    print(f"deployer {sender} nonce {nonce} balance {balance} wei")
    print(f"estimate {est} gasLimit {gas_limit} maxFee {max_fee} wei")
    if balance < gas_limit * max_fee:
        sys.exit("insufficient balance at maxFee")
    keys = step2.load_keys()
    raw, expected = sign_deploy(keys["A"], nonce, max_fee, gas_limit, data)
    sent = step2.rpc("eth_sendRawTransaction", [raw])
    print("tx", sent, "expected", expected)
    receipt = step2.wait_receipt(sent, timeout=180)
    if not receipt:
        sys.exit("no receipt before timeout; check explorer before retrying")
    print(json.dumps({k: receipt.get(k) for k in
                      ("transactionHash", "blockNumber", "status", "gasUsed",
                       "effectiveGasPrice", "contractAddress", "from")}, indent=1))
    if int(receipt["status"], 16) != 1:
        sys.exit("deployment reverted")
    deployment = {
        "contract": "SparkGaslessDemo",
        "address": receipt["contractAddress"],
        "deployer": sender,
        "txHash": receipt["transactionHash"],
        "block": int(receipt["blockNumber"], 16),
        "chainId": step2.CHAIN,
        "gasUsed": int(receipt["gasUsed"], 16),
        "effectiveGasPriceWei": int(receipt.get("effectiveGasPrice", "0x0"), 16),
        "compiler": artifact["compiler"],
        "optimizer": artifact["optimizer"],
        "evmVersion": artifact["evmVersion"],
        "explorer": f"https://atlantic.pharosscan.xyz/address/{receipt['contractAddress']}",
    }
    with open(os.path.join(HERE, "deployment.json"), "w") as f:
        json.dump(deployment, f, indent=1)
    print(json.dumps(deployment, indent=1))


if __name__ == "__main__":
    main()
