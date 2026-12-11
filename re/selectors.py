import re, sys

def parse(fn):
    insns = []  # (pc, name, operand_hex_or_None)
    for line in open(fn):
        m = re.match(r'([0-9a-f]+): (\S+)(?: 0x([0-9a-f]*))?', line.strip())
        if m:
            insns.append((int(m.group(1), 16), m.group(2), m.group(3)))
    return insns

def dispatcher_selectors(insns):
    # Find sequences: DUP1, PUSH4 sel, EQ, PUSH2 dest, JUMPI (Solidity 0.8 dispatcher)
    out = []
    for i in range(len(insns) - 4):
        pcs = [x[0] for x in insns[i:i+5]]
        names = [x[1] for x in insns[i:i+5]]
        if (names[0] == 'DUP1' and names[1] == 'PUSH4' and names[2] == 'EQ'
                and names[3] == 'PUSH2' and names[4] == 'JUMPI'):
            out.append((insns[i+1][2], insns[i+3][2], pcs[0]))
    return out

for fn in ['faucet.asm', 'targeted.asm']:
    insns = parse(fn)
    sels = dispatcher_selectors(insns)
    print(f"== {fn}: {len(sels)} dispatcher selectors ==")
    for sel, dest, pc in sels:
        print(f"  0x{sel} -> 0x{dest} (check at pc 0x{pc:x})")
    # also count LOG opcodes
    from collections import Counter
    c = Counter(n for _, n, _ in insns if n.startswith('LOG'))
    print("  LOG opcodes:", dict(c))
