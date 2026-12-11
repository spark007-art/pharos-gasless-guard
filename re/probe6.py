import json, urllib.request
RPC="https://atlantic.dplabs-internal.com"
FAUCET="0x0873E89858D3B08da1B7Bd63a8846a12FfdB1356"
TARGETED="0x78e4F60a08118F57b63f063bAC296cC38a4adA66"
USER="0x1b5c7b483471c687eda994730c2d352819e17200"; ZERO="0x0000000000000000000000000000000000000000"
def addr(a): return "0"*24 + a[2:].lower()
def u256(v): return f"{v:064x}"
def batch(calls):
    body=json.dumps([{"jsonrpc":"2.0","id":i,"method":m,"params":p} for i,(l,m,p) in enumerate(calls)]).encode()
    req=urllib.request.Request(RPC,data=body,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=60) as r: res=json.load(r)
    return {l:(("ERR "+str(r["error"].get("message","?"))[:70]) if "error" in r else r["result"]) for (l,_,_),r in zip(calls,res)}
Z=u256(0); calls=[]
def ec(label,to,mods,frm):
    w=[Z]*8
    for i,v in mods.items(): w[i]=v
    calls.append((label,"eth_call",[{"from":frm,"to":to,"data":"0x1e0cf379"+"".join(w)},"latest"]))
# bit-width boundary tests on faucet (field1, field3, field4)
for fld in [0,2,3]:
    for bits in [16,32,48,120]:
        ec(f"field{fld+1}=2^{bits}-1 [F]", FAUCET, {fld:u256(2**bits-1)}, ZERO)
        ec(f"field{fld+1}=2^{bits} [F]", FAUCET, {fld:u256(2**bits)}, ZERO)
# targeted: does any small index avoid the OOB panic? (f2=USER from=USER)
for mods,nm in [({1:addr(USER)},"f2=USER"),
                ({0:u256(1),1:addr(USER)},"f1=1 f2=USER"),
                ({1:addr(USER),2:u256(1)},"f2=USER f3=1"),
                ({1:addr(USER),3:u256(1)},"f2=USER f4=1"),
                ({0:u256(1),1:addr(USER),2:u256(1),3:u256(1)},"f1=1 f2=USER f3=1 f4=1")]:
    ec(f"[T] {nm}", TARGETED, mods, USER)
# realistic context on faucet: f1=0, f2=USER, f3=0, f4=200000, f5=1e9, f6=0, f7=ts?, f8=0, from=USER
ec("realistic USER gas200k fee1g [F]", FAUCET, {1:addr(USER),3:u256(200000),4:u256(10**9)}, USER)
ec("realistic USER gas200k fee1g [T]", TARGETED, {1:addr(USER),3:u256(200000),4:u256(10**9)}, USER)
# same but with f3=4000000 (value/amount-like)
ec("realistic USER f3=4M gas200k fee1g [F]", FAUCET, {1:addr(USER),2:u256(4000000),3:u256(200000),4:u256(10**9)}, USER)
out=batch(calls)
for k,v in out.items():
    short = v if len(v)<70 else v[:67]+"..."
    print(f"{k}: {short}")
