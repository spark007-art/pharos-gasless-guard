import json, urllib.request
RPC="https://atlantic.dplabs-internal.com"
FAUCET="0x0873E89858D3B08da1B7Bd63a8846a12FfdB1356"
TARGETED="0x78e4F60a08118F57b63f063bAC296cC38a4adA66"
A="0x363B5FB560def98038d2450815be2216378453d4"; USER="0x1b5c7b483471c687eda994730c2d352819e17200"
EOA="0xAD93B068D752C69e93ECCFCa292e1d761bcF8954"; ZERO="0x0000000000000000000000000000000000000000"
APP="0x72decea30f89e6a694e7c2c8f05c5240bc4803fc"; TOKEN="0x69d25acc7cc5d5a0dfd06618d8a2aa86b85ede40"
VAULT="0x6971878d08a820dcd2ac83a879752788ade4f6c5"
def addr(a): return "0"*24 + a[2:].lower()
def u256(v): return f"{v:064x}"
def batch(calls):
    body=json.dumps([{"jsonrpc":"2.0","id":i,"method":m,"params":p} for i,(l,m,p) in enumerate(calls)]).encode()
    req=urllib.request.Request(RPC,data=body,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=60) as r: res=json.load(r)
    return {l:(("ERR "+str(r["error"].get("message","?"))[:60]) if "error" in r else r["result"]) for (l,_,_),r in zip(calls,res)}
Z=u256(0)
calls=[]
def ec(label,to,mods,frm):
    w=[Z]*8
    for i,v in mods.items(): w[i]=v
    calls.append((label,"eth_call",[{"from":frm,"to":to,"data":"0x1e0cf379"+"".join(w)},"latest"]))
# field1 = real contracts (alone)
for nm,a in [("TOKEN",TOKEN),("APP",APP),("VAULT",VAULT),("FAUCET",FAUCET),("TARGETED",TARGETED)]:
    ec(f"f1={nm}", FAUCET, {0:addr(a)}, ZERO)
# field2 = sender, from matches
for nm,a in [("USER",USER),("A",A),("EOA",EOA)]:
    ec(f"f2={nm} from={nm}", FAUCET, {1:addr(a)}, a)
    ec(f"f2={nm} from={nm} [T]", TARGETED, {1:addr(a)}, a)
# field1=TOKEN + field2=sender
for nm,a in [("USER",USER),("A",A),("EOA",EOA)]:
    ec(f"f1=TOKEN f2={nm} from={nm}", FAUCET, {0:addr(TOKEN),1:addr(a)}, a)
    ec(f"f1=TOKEN f2={nm} from={nm} [T]", TARGETED, {0:addr(TOKEN),1:addr(a)}, a)
# field1=TOKEN + f2=sender + realistic gas/fee
ec("f1=TOKEN f2=USER gas200k fee1g from=USER", FAUCET, {0:addr(TOKEN),1:addr(USER),3:u256(200000),4:u256(10**9)}, USER)
ec("f1=TOKEN f2=USER gas200k fee1g from=USER [T]", TARGETED, {0:addr(TOKEN),1:addr(USER),3:u256(200000),4:u256(10**9)}, USER)
# which field is the target? set each field to APP (from=0, rest 0)
for i in range(8):
    ec(f"field{i+1}=APP", FAUCET, {i:addr(APP)}, ZERO)
# f1=TOKEN f2=USER f3=APP (target in field3?)
ec("f1=TOKEN f2=USER f3=APP from=USER", FAUCET, {0:addr(TOKEN),1:addr(USER),2:addr(APP)}, USER)
ec("f1=TOKEN f2=USER f3=APP from=USER [T]", TARGETED, {0:addr(TOKEN),1:addr(USER),2:addr(APP)}, USER)
out=batch(calls)
for k,v in out.items(): print(f"{k}: {v}")
