import json
from Crypto.Hash import keccak
import coincurve

tx = json.load(open("event-tx.json"))[0]["result"]
SENDER = tx["from"].lower()
def hx(s): return bytes.fromhex(s[2:] if s.startswith("0x") else s)
def k256(b): return keccak.new(digest_bits=256, data=b).digest()

def rlp_encode(obj):
    if isinstance(obj, bytes):
        if len(obj) == 1 and obj[0] < 0x80: return obj
        if len(obj) <= 55: return bytes([0x80 + len(obj)]) + obj
        l = len(obj).to_bytes((len(obj).bit_length() + 7)//8, "big")
        return bytes([0xb7 + len(l)]) + l + obj
    if isinstance(obj, int):
        return rlp_encode(b"" if obj == 0 else obj.to_bytes((obj.bit_length() + 7)//8, "big"))
    if isinstance(obj, list):
        payload = b"".join(rlp_encode(x) for x in obj)
        if len(payload) <= 55: return bytes([0xc0 + len(payload)]) + payload
        l = len(payload).to_bytes((len(payload).bit_length() + 7)//8, "big")
        return bytes([0xf7 + len(l)]) + l + payload
    raise TypeError(obj)

chainId = int(tx["chainId"], 16)
nonce = int(tx["nonce"], 16)
maxPrio = int(tx["maxPriorityFeePerGas"], 16)
maxFee = int(tx["maxFeePerGas"], 16)
gasPrice = int(tx["gasPrice"], 16)
gas = int(tx["gas"], 16)
to = hx(tx["to"])
value = int(tx["value"], 16)
data = hx(tx["input"])
accessList = []  # empty
payer = hx(tx["payer"])
payerData = hx(tx["payerData"])
v = int(tx["v"], 16); r = int(tx["r"], 16); s = int(tx["s"], 16)

def try_recover(name, payload):
    h = k256(payload)
    sig = r.to_bytes(32,"big") + s.to_bytes(32,"big") + bytes([v])
    try:
        pub = coincurve.PublicKey.from_signature_and_message(sig, h, hasher=None)
        addr = "0x" + k256(pub.format(compressed=False)[1:])[-20:].hex()
        mark = "  <== MATCH sender!" if addr.lower() == SENDER else ""
        print(f"{name}: {addr}{mark}")
        return addr.lower() == SENDER
    except Exception as e:
        print(f"{name}: ecrecover error {e}")
        return False

base1559 = [chainId, nonce, maxPrio, maxFee, gas, to, value, data, accessList]
baseLegacy = [chainId, nonce, gasPrice, gas, to, value, data, accessList]
cands = {}
cands["A 0x53|1559+payer+payerData"] = b"\x53" + rlp_encode(base1559 + [payer, payerData])
cands["B 0x53|1559+payer"] = b"\x53" + rlp_encode(base1559 + [payer])
cands["C 0x53|1559+payerData+payer"] = b"\x53" + rlp_encode(base1559 + [payerData, payer])
cands["D 0x53|1559 (no payer)"] = b"\x53" + rlp_encode(base1559)
cands["E 0x53|legacy+payer+payerData"] = b"\x53" + rlp_encode(baseLegacy + [payer, payerData])
cands["F 0x53|1559+[payer,payerData] nested"] = b"\x53" + rlp_encode(base1559 + [[payer, payerData]])
cands["G 0x53|1559+payer+payerData+gasPrice"] = b"\x53" + rlp_encode(base1559 + [payer, payerData, gasPrice])
cands["H rlp(1559+payer+payerData) no prefix"] = rlp_encode(base1559 + [payer, payerData])
cands["I 0x53|1559+payerData only"] = b"\x53" + rlp_encode(base1559 + [payerData])
cands["J 0x53|[nonce..]+payer+payerData+chainId"] = b"\x53" + rlp_encode([nonce, maxPrio, maxFee, gas, to, value, data, accessList, payer, payerData, chainId])
cands["K 0x53|1559+payer+payerData, payer as int"] = b"\x53" + rlp_encode(base1559 + [int.from_bytes(payer,"big"), payerData])
cands["L 0x02|1559 (plain 1559, sanity)"] = b"\x02" + rlp_encode(base1559)
found = False
for name, p in cands.items():
    if try_recover(name, p): found = True
print("sender:", SENDER)
print("FOUND" if found else "NO MATCH among candidates")
