import json, urllib.request
RPC = "https://atlantic.dplabs-internal.com"
FAUCET = "0x0873E89858D3B08da1B7Bd63a8846a12FfdB1356"
TARGETED = "0x78e4F60a08118F57b63f063bAC296cC38a4adA66"
OWNER = "0x014de0228fbc3373add6c0d1c195a0e22495f4d5"
VAULT = "0x6971878d08a820dcd2ac83a879752788ade4f6c5"
A="0x363B5FB560def98038d2450815be2216378453d4"; B="0x8A0D753A2081EFC7bbB8a8b2391D37090d258b34"
C="0xb5171Df8206182d3d426F8978154C379B1dc4277"; USER="0x1b5c7b483471c687eda994730c2d352819e17200"
EOA="0xAD93B068D752C69e93ECCFCa292e1d761bcF8954"; ZERO="0x0000000000000000000000000000000000000000"
APP="0x72decea30f89e6a694e7c2c8f05c5240bc4803fc"; TOKEN="0x69d25acc7cc5d5a0dfd06618d8a2aa86b85ede40"

def batch(calls):
    # calls: list of (label, method, params)
    body = json.dumps([{"jsonrpc":"2.0","id":i,"method":m,"params":p} for i,(l,m,p) in enumerate(calls)]).encode()
    req = urllib.request.Request(RPC, data=body, headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        res = json.load(r)
    out = {}
    for (label,_,_), r in zip(calls, res):
        if "error" in r: out[label] = "ERR "+str(r["error"].get("message","?"))[:100]
        else: out[label] = r["result"]
    return out

def addr(a): return "0"*24 + a[2:].lower()
def u256(v): return f"{v:064x}"

calls = []
def ec(label, to, data, frm="0x0000000000000000000000000000000000000000"):
    calls.append((label, "eth_call", [{"from":frm,"to":to,"data":data}, "latest"]))

# A. full struct getters, faucet only, 6 addresses
for nm, a in [("A",A),("B",B),("C",C),("USER",USER),("EOA",EOA),("ZERO",ZERO)]:
    ec(f"bfc28e79({nm})", FAUCET, "0xbfc28e79"+addr(a))
    ec(f"bfd2385e({nm})", FAUCET, "0xbfd2385e"+addr(a))
# B. reverters with from=owner, no args + 1 addr + 2 addr + addr+u256
for s in ["89a005be","cc17faa0","e80a1b3f"]:
    for t,tn in [(FAUCET,"F"),(TARGETED,"T")]:
        ec(f"{s}[{tn}] owner/noargs", t, "0x"+s, frm=OWNER)
        ec(f"{s}[{tn}] owner/addrA", t, "0x"+s+addr(A), frm=OWNER)
        ec(f"{s}[{tn}] owner/addr+u256", t, "0x"+s+addr(A)+u256(1000), frm=OWNER)
        ec(f"{s}[{tn}] owner/2addr", t, "0x"+s+addr(A)+addr(B), frm=OWNER)
for s in ["ccaeb30b"]:
    ec(f"{s}[T] owner/noargs", TARGETED, "0x"+s, frm=OWNER)
    ec(f"{s}[T] owner/addrA", TARGETED, "0x"+s+addr(A), frm=OWNER)
# C. 2819f26b with target-ish addresses
for nm, a in [("APP",APP),("TOKEN",TOKEN),("FAUCET",FAUCET),("TARGETED",TARGETED),("VAULT",VAULT)]:
    ec(f"2819f26b({nm})", TARGETED, "0x2819f26b"+addr(a))
# D. willPay? 1e0cf379 with realistic contexts (8 words). Field order unknown; try (sender,target,value,gasLimit,maxFee,maxPrio,?,?,?) variants
# try 1: (USER, APP, 0, 200000, 2e9, 0, 0, 0)
ctx1 = addr(USER)+addr(APP)+u256(0)+u256(200000)+u256(2000000000)+u256(0)+u256(0)+u256(0)
# try 2: (USER, APP, 0, 200000, 1e9, 0, 0, 0)
ctx2 = addr(USER)+addr(APP)+u256(0)+u256(200000)+u256(1000000000)+u256(0)+u256(0)+u256(0)
# try 3: zero sender, APP target
ctx3 = addr(ZERO)+addr(APP)+u256(0)+u256(200000)+u256(1000000000)+u256(0)+u256(0)+u256(0)
# try 4: (A, APP, ...)
ctx4 = addr(A)+addr(APP)+u256(0)+u256(200000)+u256(1000000000)+u256(0)+u256(0)+u256(0)
# try 5: (USER, FaucetSponsor as target, ...)
ctx5 = addr(USER)+addr(FAUCET)+u256(0)+u256(200000)+u256(1000000000)+u256(0)+u256(0)+u256(0)
# try 6: all words = 1
ctx6 = u256(1)*8
# try 7: gasLimit huge
ctx7 = addr(USER)+addr(APP)+u256(0)+u256(10**9)+u256(1000000000)+u256(0)+u256(0)+u256(0)
for i, ctx in enumerate([ctx1,ctx2,ctx3,ctx4,ctx5,ctx6,ctx7], 1):
    ec(f"1e0cf379[F] ctx{i}", FAUCET, "0x1e0cf379"+ctx)
    ec(f"1e0cf379[T] ctx{i}", TARGETED, "0x1e0cf379"+ctx)
# E. vault code + balances
calls.append(("vault-code","eth_getCode",[VAULT,"latest"]))
calls.append(("vault-bal","eth_getBalance",[VAULT,"latest"]))
calls.append(("faucet-bal","eth_getBalance",[FAUCET,"latest"]))
calls.append(("targeted-bal","eth_getBalance",[TARGETED,"latest"]))
# exact 7b80889b values again
ec("7b80889b[F]", FAUCET, "0x7b80889b")
ec("7b80889b[T]", TARGETED, "0x7b80889b")
ec("84425102[F]", FAUCET, "0x84425102")
ec("5d583631[F]", FAUCET, "0x5d583631")

out = batch(calls)
for k, v in out.items():
    if v.startswith("0x") and len(v) > 140:
        # pretty-print long returns as words
        h = v[2:]
        words = [h[i:i+64] for i in range(0, len(h), 64)]
        print(f"{k}: ({len(words)} words)")
        for j, w in enumerate(words):
            print(f"    [{j}] 0x{w} = {int(w,16)}")
    else:
        print(f"{k}: {v}")
