import json, urllib.request
RPC="https://atlantic.dplabs-internal.com"
FAUCET="0x0873E89858D3B08da1B7Bd63a8846a12FfdB1356"
EOA="0xAD93B068D752C69e93ECCFCa292e1d761bcF8954"; ZERO="0x0000000000000000000000000000000000000000"
def addr(a): return "0"*24 + a[2:].lower()
def u256(v): return f"{v:064x}"
def batch(calls):
    body=json.dumps([{"jsonrpc":"2.0","id":i,"method":m,"params":p} for i,(l,m,p) in enumerate(calls)]).encode()
    req=urllib.request.Request(RPC,data=body,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=60) as r: res=json.load(r)
    return {l:(("ERR "+str(r["error"].get("message","?"))[:60]) if "error" in r else r["result"]) for (l,_,_),r in zip(calls,res)}
Z=u256(0); calls=[]
def ec(label,mods,frm):
    w=[Z]*8
    for i,v in mods.items(): w[i]=v
    calls.append((label,"eth_call",[{"from":frm,"to":FAUCET,"data":"0x1e0cf379"+"".join(w)},"latest"]))
# fee = field4 * field5 ? pool ~1000 PHRS = 1e21 wei. Test fees far above pool.
ec("EOA gas200k maxFee1e19 (fee 2e24)", {1:addr(EOA),3:u256(200000),4:u256(10**19)}, EOA)
ec("EOA gas2^64-1 maxFee1e18", {1:addr(EOA),3:u256(2**64-1),4:u256(10**18)}, EOA)
ec("EOA gas200k maxFee1e15 (fee 2e20)", {1:addr(EOA),3:u256(200000),4:u256(10**15)}, EOA)
# maybe fee uses field3 instead: field3=2^64-1 with field5 huge
ec("EOA f3=2^64-1 maxFee1e19", {1:addr(EOA),2:u256(2**64-1),4:u256(10**19)}, EOA)
# maybe fee = field3*field5 with field3 as amount?
ec("EOA f3=4M maxFee1e19", {1:addr(EOA),2:u256(4000000),4:u256(10**19)}, EOA)
out=batch(calls)
for k,v in out.items(): print(f"{k}: {v}")
