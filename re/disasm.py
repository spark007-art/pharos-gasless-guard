#!/usr/bin/env python3
"""Minimal EVM disassembler: linear sweep, PUSH operands skipped.
Usage: disasm.py <hexfile> [out.txt]
"""
import sys

OPS = {
    0x00: "STOP", 0x01: "ADD", 0x02: "MUL", 0x03: "SUB", 0x04: "DIV",
    0x05: "SDIV", 0x06: "MOD", 0x07: "SMOD", 0x08: "ADDMOD", 0x09: "MULMOD",
    0x0a: "EXP", 0x0b: "SIGNEXTEND", 0x10: "LT", 0x11: "GT", 0x12: "SLT",
    0x13: "SGT", 0x14: "EQ", 0x15: "ISZERO", 0x16: "AND", 0x17: "OR",
    0x18: "XOR", 0x19: "NOT", 0x1a: "BYTE", 0x1b: "SHL", 0x1c: "SHR",
    0x1d: "SAR", 0x20: "SHA3", 0x30: "ADDRESS", 0x31: "BALANCE",
    0x32: "ORIGIN", 0x33: "CALLER", 0x34: "CALLVALUE", 0x35: "CALLDATALOAD",
    0x36: "CALLDATASIZE", 0x37: "CALLDATACOPY", 0x38: "CODESIZE",
    0x39: "CODECOPY", 0x3a: "GASPRICE", 0x3b: "EXTCODESIZE", 0x3c: "EXTCODECOPY",
    0x3d: "RETURNDATASIZE", 0x3e: "RETURNDATACOPY", 0x3f: "EXTCODEHASH",
    0x40: "BLOCKHASH", 0x41: "COINBASE", 0x42: "TIMESTAMP", 0x43: "NUMBER",
    0x44: "PREVRANDAO", 0x45: "GASLIMIT", 0x46: "CHAINID", 0x47: "SELFBALANCE",
    0x48: "BASEFEE", 0x49: "BLOBHASH", 0x4a: "BLOBBASEFEE", 0x50: "POP",
    0x51: "MLOAD", 0x52: "MSTORE", 0x53: "MSTORE8", 0x54: "SLOAD",
    0x55: "SSTORE", 0x56: "JUMP", 0x57: "JUMPI", 0x58: "PC", 0x59: "MSIZE",
    0x5a: "GAS", 0x5b: "JUMPDEST", 0x5f: "PUSH0", 0xf0: "CREATE",
    0xf1: "CALL", 0xf2: "CALLCODE", 0xf3: "RETURN", 0xf4: "DELEGATECALL",
    0xf5: "CREATE2", 0xf8: "SELFDESTRUCT", 0xfd: "REVERT", 0xfe: "INVALID",
    0xff: "SELFDESTRUCT",
}
for i in range(0x60, 0x80):
    OPS[i] = f"PUSH{i - 0x5f}"
for i in range(0x80, 0x90):
    OPS[i] = f"DUP{i - 0x7f}"
for i in range(0x90, 0xa0):
    OPS[i] = f"SWAP{i - 0x8f}"
for i in range(0xa0, 0xa5):
    OPS[i] = f"LOG{i - 0xa0}"


def disassemble(code: bytes):
    """Yield (pc, opname, operand_bytes_or_None)."""
    pc = 0
    n = len(code)
    while pc < n:
        op = code[pc]
        name = OPS.get(op, f"UNKNOWN_{op:02x}")
        if 0x60 <= op <= 0x7f:
            k = op - 0x5f
            operand = code[pc + 1: pc + 1 + k]
            yield pc, name, operand
            pc += 1 + k
        else:
            yield pc, name, None
            pc += 1


def main():
    hextext = open(sys.argv[1]).read().strip()
    if hextext.startswith("0x"):
        hextext = hextext[2:]
    code = bytes.fromhex(hextext)
    out = open(sys.argv[2], "w") if len(sys.argv) > 2 else sys.stdout
    for pc, name, operand in disassemble(code):
        if operand is not None:
            out.write(f"{pc:05x}: {name} 0x{operand.hex()}\n")
        else:
            out.write(f"{pc:05x}: {name}\n")
    if out is not sys.stdout:
        out.close()


if __name__ == "__main__":
    main()
