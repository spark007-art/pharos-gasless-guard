import sys, re
def load(fn):
    insns=[]
    for line in open(fn):
        m=re.match(r'([0-9a-f]+): (\S+)(?: 0x([0-9a-f]*))?', line.strip())
        if m: insns.append((int(m.group(1),16), m.group(2), m.group(3)))
    return insns
def show(fn, start, end):
    insns=load(fn)
    print(f"--- {fn} 0x{start:x}..0x{end:x} ---")
    for pc,n,o in insns:
        if start<=pc<end:
            print(f"{pc:05x}: {n}" + (f" 0x{o}" if o is not None else ""))
show('faucet.asm', 0x35a, 0x3cd)   # 1e0cf379
show('faucet.asm', 0x3cd, 0x498)   # 3a4c651f
