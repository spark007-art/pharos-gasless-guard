import re
def load(fn):
    insns=[]
    for line in open(fn):
        m=re.match(r'([0-9a-f]+): (\S+)(?: 0x([0-9a-f]*))?', line.strip())
        if m: insns.append((int(m.group(1),16), m.group(2), m.group(3)))
    return insns
def show(fn, start, end, title):
    insns=load(fn)
    print(f"--- {title} {fn} 0x{start:x}..0x{end:x} ---")
    for pc,n,o in insns:
        if start<=pc<end:
            print(f"{pc:05x}: {n}" + (f" 0x{o}" if o is not None else ""))
show('faucet.asm', 0x0d29, 0x0d82, "bfc28e79")
show('faucet.asm', 0x0d82, 0x0dd6, "bfd2385e")
show('faucet.asm', 0x0a23, 0x0a78, "89a005be")
show('faucet.asm', 0x0ea6, 0x0ed9, "e80a1b3f")
