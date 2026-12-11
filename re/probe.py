import json, urllib.request

RPC = "https://atlantic.dplabs-internal.com"
FAUCET = "0x0873E89858D3B08da1B7Bd63a8846a12FfdB1356"
TARGETED = "0x78e4F60a08118F57b63f063bAC296cC38a4adA66"

def rpc(method, params):
    body = json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params}).encode()
    req = urllib.request.Request(RPC, data=body, headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def call(to, data, frm="0x0000000000000000000000000000000000000000", block="latest"):
    r = rpc("eth_call", [{"from":frm,"to":to,"data":data}, block])
    if "error" in r: return f"ERR {r['error'].get('message','?')[:120]}"
    return r["result"]

def addr(a): return "0"*24 + a[2:].lower()
def u256(v): return f"{v:064x}"

sels = ["1e0cf379","2819f26b","3a4c651f","5d583631","7b103999","7b80889b","84425102","89a005be","bfc28e79","bfd2385e","cc17faa0","ccaeb30b","e80a1b3f"]
# sanity checks on known functions first
print("== sanity (faucet) ==")
print("owner()            ", call(FAUCET, "0x8da5cb5b"))
print("periodSeconds()    ", call(FAUCET, "0xf4514fa3"))
print("currentPeriod()    ", call(FAUCET, "0x06040618"))
print("proxiableUUID()    ", call(FAUCET, "0x52d1902d"))
print("UPGRADE_IFACE_VER  ", call(FAUCET, "0xad3cb1cc"))
print("== sanity (targeted) ==")
print("owner()            ", call(TARGETED, "0x8da5cb5b"))
print("proxiableUUID()    ", call(TARGETED, "0x52d1902d"))

A = "0x363B5FB560def98038d2450815be2216378453d4"
USER = "0x1b5c7b483471c687eda994730c2d352819e17200"
ZERO = "0x0000000000000000000000000000000000000000"

argsets = {
  "noargs": "",
  "addr(A)": addr(A),
  "addr(USER)": addr(USER),
  "addr(0)": addr(ZERO),
  "u256(0)": u256(0),
  "u256(1)": u256(1),
  "addr+u256": addr(A)+u256(0),
  "u256x8": u256(0)*8,
}
for target, tname in [(FAUCET,"FAUCET"), (TARGETED,"TARGETED")]:
    print(f"== probing {tname} ==")
    for s in sels:
        # skip selectors that don't exist on this contract
        if tname=="TARGETED" and s in ("5d583631","84425102","bfc28e79","bfd2385e"):
            continue
        if tname=="FAUCET" and s in ("2819f26b","ccaeb30b"):
            continue
        line = f"0x{s}: "
        for an, args in argsets.items():
            r = call(target, "0x"+s+args)
            ok = not r.startswith("ERR")
            short = r if len(r) < 70 else r[:67]+"..."
            line += f" [{an}:{'OK '+short if ok else 'REVERT'}]"
        print(line)
