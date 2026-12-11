import json, urllib.request
RPC="https://atlantic.dplabs-internal.com"
FAUCET="0x0873E89858D3B08da1B7Bd63a8846a12FfdB1356"
USER="0x1b5c7b483471c687eda994730c2d352819e17200"; EOA="0xAD93B068D752C69e93ECCFCa292e1d761bcF8954"; ZERO="0x0000000000000000000000000000000000000000"
def addr(a): return "0"*24 + a[2:].lower()
def u256(v): return f"{v:064x}"
def batch(calls):
    body=json.dumps([{"jsonrpc":"2.0","id":i,"method":m,"params":p} for i,(l,m,p) in enumerate(calls)]).encode()
    req=urllib.request.Request(RPC,data=body,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=60) as r: res=json.load(r)
    return {l:(("ERR "+str(r["error"].get("message","?"))[:60]) if "error" in r else r["result"]) for (l,_,_),r in zip(calls,res)}
Z=u256(0); calls=[]
def ec(label,to,mods,frm):
    w=[Z]*8
    for i,v in mods.items(): w[i]=v
    calls.append((label,"eth_call",[{"from":frm,"to":to,"data":"0x1e0cf379"+"".join(w)},"latest"]))
ec("field1=1", FAUCET, {0:u256(1)}, ZERO)
for fld in [2,3]:
    for bits in [64,96]:
        ec(f"field{fld+1}=2^{bits}-1", FAUCET, {fld:u256(2**bits-1)}, ZERO)
        ec(f"field{fld+1}=2^{bits}", FAUCET, {fld:u256(2**bits)}, ZERO)
# fee/quota: field4=gas, field5=maxFee. limit=1e16. USER remaining=1e16-87122e9=9912878000000000
# EOA fresh, fee 2e17 (over) / 1e16 (==limit) / 8e15 (under)
ec("EOA gas200k fee1e12 (fee 2e17)", FAUCET, {1:addr(EOA),3:u256(200000),4:u256(10**12)}, EOA)
ec("EOA gas200k fee5e10 (fee 1e16)", FAUCET, {1:addr(EOA),3:u256(200000),4:u256(5*10**10)}, EOA)
ec("EOA gas200k fee4e10 (fee 8e15)", FAUCET, {1:addr(EOA),3:u256(200000),4:u256(4*10**10)}, EOA)
ec("USER gas200k fee5e10 (fee 1e16)", FAUCET, {1:addr(USER),3:u256(200000),4:u256(5*10**10)}, USER)
ec("USER gas200k fee4e10 (fee 8e15)", FAUCET, {1:addr(USER),3:u256(200000),4:u256(4*10**10)}, USER)
# is field5 the fee? try huge gas with tiny fee: gas=1e9, fee=1 -> product 1e9 (tiny) -> TRUE expected if product formula
ec("EOA gas1e9 fee1", FAUCET, {1:addr(EOA),3:u256(10**9),4:u256(1)}, EOA)
# and tiny gas huge fee: gas=1, fee=1e12 -> product 1e12 -> TRUE expected
ec("EOA gas1 fee1e12", FAUCET, {1:addr(EOA),3:u256(1),4:u256(10**12)}, EOA)
out=batch(calls)
for k,v in out.items(): print(f"{k}: {v}")
