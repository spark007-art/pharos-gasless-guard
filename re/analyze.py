import re, json
from collections import defaultdict

def parse(fn):
    insns = []
    for line in open(fn):
        m = re.match(r'([0-9a-f]+): (\S+)(?: 0x([0-9a-f]*))?', line.strip())
        if m:
            insns.append((int(m.group(1), 16), m.group(2), m.group(3)))
    return insns

def dispatcher(insns):
    out = []  # (selector, wrapper_pc, impl_pc)
    for i in range(len(insns) - 4):
        names = [x[1] for x in insns[i:i+5]]
        if (names[0]=='DUP1' and names[1]=='PUSH4' and names[2]=='EQ'
                and names[3]=='PUSH2' and names[4]=='JUMPI'):
            sel, dest = insns[i+1][2], insns[i+3][2]
            # wrapper at dest: JUMPDEST, PUSH2 impl, JUMP
            j = next((k for k,(pc,n,o) in enumerate(insns) if pc==int(dest,16)), None)
            impl = None
            if j is not None and insns[j+1][1]=='PUSH2' and insns[j+2][1]=='JUMP':
                impl = insns[j+1][2]
            out.append((sel, dest, impl))
    return out

for name in ['faucet','targeted']:
    insns = parse(f'{name}.asm')
    # metadata trailer: find 0xa264 'ipfs' marker in raw hex
    raw = open(f'{name}.hex').read().strip()
    if raw.startswith('0x'): raw = raw[2:]
    code = bytes.fromhex(raw)
    meta = code.find(bytes.fromhex('a26469706673'))  # a2 64 'ipfs'
    if meta < 0: meta = code.find(bytes.fromhex('a165627a7a72'))  # bzzr
    print(f"== {name}: code {len(code)} bytes, metadata at {meta} (0x{meta:x})" if meta>0 else f"== {name}: no metadata marker")
    d = dispatcher(insns)
    impls = sorted(int(impl,16) for _,_,impl in d if impl)
    print(f"  {len(d)} selectors, impl blocks: {[hex(x) for x in impls]}")
    by_pc = {pc:(n,o) for pc,n,o in insns}
    # feature extraction per impl block
    for sel, dest, impl in d:
        start = int(impl,16)
        nxt = min([x for x in impls if x>start] + [meta if meta>0 else len(code)])
        blk = [(pc,n,o) for pc,n,o in insns if start <= pc < nxt]
        feats = defaultdict(list)
        for pc,n,o in blk:
            if n=='CALLDATALOAD':
                # find preceding PUSH (offset) within 3 insns
                idx = next(k for k,(p,_,_) in enumerate(blk) if p==pc)
                for q in range(max(0,idx-3), idx):
                    if blk[q][1].startswith('PUSH') and blk[q][2] is not None:
                        feats['calldataload'].append('0x'+blk[q][2]); break
            if n in ('SLOAD','SSTORE'):
                idx = next(k for k,(p,_,_) in enumerate(blk) if p==pc)
                for q in range(max(0,idx-3), idx):
                    if blk[q][1].startswith('PUSH') and blk[q][2] is not None:
                        feats[n.lower()].append('slot?0x'+blk[q][2]); break
            if n.startswith('LOG'):
                # look back up to 12 insns for PUSH32 topic candidates
                idx = next(k for k,(p,_,_) in enumerate(blk) if p==pc)
                for q in range(max(0,idx-14), idx):
                    if blk[q][1]=='PUSH32' and blk[q][2] and len(blk[q][2])==64:
                        feats['logtopics'].append('0x'+blk[q][2])
            if n=='CALL' or n=='DELEGATECALL' or n=='STATICCALL':
                idx = next(k for k,(p,_,_) in enumerate(blk) if p==pc)
                for q in range(max(0,idx-25), idx):
                    if blk[q][1]=='PUSH4' and blk[q][2]:
                        feats['callselectors'].append('0x'+blk[q][2])
            if n=='CALLDATACOPY':
                idx = next(k for k,(p,_,_) in enumerate(blk) if p==pc)
                pushes=[]
                for q in range(max(0,idx-6), idx):
                    if blk[q][1].startswith('PUSH') and blk[q][2] is not None:
                        pushes.append('0x'+blk[q][2])
                feats['calldatacopy'].append(','.join(pushes))
            if n in ('CALLER','ORIGIN','CALLVALUE','GAS','ADDRESS'):
                feats['env'].append(n)
        # dedupe preserving order
        f2 = {k: sorted(set(v)) for k,v in feats.items()}
        print(f"  0x{sel} impl=0x{start:x} len~{nxt-start}B {json.dumps(f2)}")
    # all PUSH32 topic-like constants in whole file (before metadata)
    topics = set()
    for pc,n,o in insns:
        if meta>0 and pc>=meta: break
        if n=='PUSH32' and o and len(o)==64:
            topics.add('0x'+o)
    print(f"  PUSH32 constants (topic candidates): {len(topics)}")
    for t in sorted(topics):
        print(f"    {t}")
