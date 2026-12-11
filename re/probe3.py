import json, urllib.request
RPC = "https://atlantic.dplabs-internal.com"
FAUCET = "0x0873E89858D3B08da1B7Bd63a8846a12FfdB1356"
TARGETED = "0x78e4F60a08118F57b63f063bAC296cC38a4adA66"
A="0x363B5FB560def98038d2450815be2216378453d4"; USER="0x1b5c7b483471c687eda994730c2d352819e17200"
EOA="0xAD93B068D752C69e93ECCFCa292e1d761bcF8954"; ZERO="0x0000000000000000000000000000000000000000"
APP="0x72decea30f89e6a694e7c2c8f05c5240bc4803fc"; TOKEN="0x69d25acc7cc5d5a0dfd06618d8a2aa86b85ede40"
def addr(a): return "0"*24 + a[2:].lower()
def u256(v): return f"{v:064x}"
def batch(calls):
    body = json.dumps([{"jsonrpc":"2.0","id":i,"method":m,"params":p} for i,(l,m,p) in enumerate(calls)]).encode()
    req = urllib.request.Request(RPC, data=body, headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=60) as r: res = json.load(r)
    return {label: ("ERR "+str(r["error"].get("message","?"))[:80] if "error" in r else r["result"]) for (label,_,_), r in zip(calls, res)}
calls=[]
def ec(label, to, data, frm):
    calls.append((label,"eth_call",[{"from":frm,"to":to,"data":data},"latest"]))
# willPay with from == sender (field1)
tests = {
 "ctxA USER/APP/0/200k/1g": (addr(USER)+addr(APP)+u256(0)+u256(200000)+u256(10**9)+u256(0)+u256(0)+u256(0), USER),
 "ctxB A/APP/0/200k/1g": (addr(A)+addr(APP)+u256(0)+u256(200000)+u256(10**9)+u256(0)+u256(0)+u256(0), A),
 "ctxC USER/APP/0/200k/2g": (addr(USER)+addr(APP)+u256(0)+u256(200000)+u256(2*10**9)+u256(0)+u256(0)+u256(0), USER),
 "ctxE USER/FAUCET/0/200k/1g": (addr(USER)+addr(FAUCET)+u256(0)+u256(200000)+u256(10**9)+u256(0)+u256(0)+u256(0), USER),
 "ctxF USER/APP/0/116241/1g": (addr(USER)+addr(APP)+u256(0)+u256(116241)+u256(10**9)+u256(0)+u256(0)+u256(0), USER),
 "ctxG EOA/APP/0/200k/1g": (addr(EOA)+addr(APP)+u256(0)+u256(200000)+u256(10**9)+u256(0)+u256(0)+u256(0), EOA),
 "ctxH USER/TOKEN/0/200k/1g": (addr(USER)+addr(TOKEN)+u256(0)+u256(200000)+u256(10**9)+u256(0)+u256(0)+u256(0), USER),
 "ctxI sender-in-field2 APP/USER": (addr(APP)+addr(USER)+u256(0)+u256(200000)+u256(10**9)+u256(0)+u256(0)+u256(0), USER),
 "ctxJ USER/APP/0/200k/1g maxPrio=1g": (addr(USER)+addr(APP)+u256(0)+u256(200000)+u256(10**9)+u256(10**9)+u256(0)+u256(0), USER),
 "ctxK USER/APP/0/200k/1g w6=1": (addr(USER)+addr(APP)+u256(0)+u256(200000)+u256(10**9)+u256(0)+u256(1)+u256(0), USER),
 "ctxL USER/APP/0/200k/1g w7=1": (addr(USER)+addr(APP)+u256(0)+u256(200000)+u256(10**9)+u256(0)+u256(0)+u256(1), USER),
 "ctxM USER/APP/0/200k/1g w3=1": (addr(USER)+addr(APP)+u256(1)+u256(200000)+u256(10**9)+u256(0)+u256(0)+u256(0), USER),
}
for name,(ctx,frm) in tests.items():
    ec(name+" [F]", FAUCET, "0x1e0cf379"+ctx, frm)
    ec(name+" [T]", TARGETED, "0x1e0cf379"+ctx, frm)
# 89a005be with uint args (period? index?) as owner and as zero
OWNER="0x014de0228fbc3373add6c0d1c195a0e22495f4d5"
for v in [0,1,20860,40]:
    ec(f"89a005be u256({v}) [F]", FAUCET, "0x89a005be"+u256(v), ZERO)
    ec(f"89a005be u256({v}) [F] owner", FAUCET, "0x89a005be"+u256(v), OWNER)
out = batch(calls)
for k,v in out.items(): print(f"{k}: {v}")
