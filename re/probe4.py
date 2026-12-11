import json, urllib.request
RPC="https://atlantic.dplabs-internal.com"
FAUCET="0x0873E89858D3B08da1B7Bd63a8846a12FfdB1356"
A="0x363B5FB560def98038d2450815be2216378453d4"; USER="0x1b5c7b483471c687eda994730c2d352819e17200"
ZERO="0x0000000000000000000000000000000000000000"
APP="0x72decea30f89e6a694e7c2c8f05c5240bc4803fc"
def addr(a): return "0"*24 + a[2:].lower()
def u256(v): return f"{v:064x}"
def batch(calls):
    body=json.dumps([{"jsonrpc":"2.0","id":i,"method":m,"params":p} for i,(l,m,p) in enumerate(calls)]).encode()
    req=urllib.request.Request(RPC,data=body,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=60) as r: res=json.load(r)
    return {l:(("ERR "+str(r["error"].get("message","?"))[:60]) if "error" in r else r["result"]) for (l,_,_),r in zip(calls,res)}
Z=u256(0)
base=[Z]*8
def ctx(mods, frm):
    w=list(base)
    for i,v in mods.items(): w[i]=v
    return "".join(w), frm
calls=[]
def ec(label,to,data,frm):
    calls.append((label,"eth_call",[{"from":frm,"to":to,"data":data},"latest"]))
tests=[
 ("baseline all-zero", {}, ZERO),
 ("f1 sender=USER", {0:addr(USER)}, USER),
 ("f1 sender=A", {0:addr(A)}, A),
 ("f2 target=APP", {1:addr(APP)}, ZERO),
 ("f3 =1", {2:u256(1)}, ZERO),
 ("f3 =4M", {2:u256(4000000)}, ZERO),
 ("f4 gas=200000", {3:u256(200000)}, ZERO),
 ("f4 gas=116241", {3:u256(116241)}, ZERO),
 ("f5 maxFee=1gwei", {4:u256(10**9)}, ZERO),
 ("f5 maxFee=2gwei", {4:u256(2*10**9)}, ZERO),
 ("f6 =1gwei", {5:u256(10**9)}, ZERO),
 ("f6 =1", {5:u256(1)}, ZERO),
 ("f7 =1", {6:u256(1)}, ZERO),
 ("f7 =timestamp", {6:u256(1796825372)}, ZERO),
 ("f8 =1", {7:u256(1)}, ZERO),
 ("f8 =20860", {7:u256(20860)}, ZERO),
 ("f1 USER + f2 APP", {0:addr(USER),1:addr(APP)}, USER),
 ("f1 USER + f4 200k", {0:addr(USER),3:u256(200000)}, USER),
 ("f1 USER + f5 1g", {0:addr(USER),4:u256(10**9)}, USER),
 ("f1 USER + f7 ts", {0:addr(USER),6:u256(1796825372)}, USER),
 ("f1 USER + f8 20860", {0:addr(USER),7:u256(20860)}, USER),
]
for name,mods,frm in tests:
    data,frm2=ctx(mods,frm)
    ec(name, FAUCET, "0x1e0cf379"+data, frm2)
out=batch(calls)
for k,v in out.items(): print(f"{k}: {v}")
