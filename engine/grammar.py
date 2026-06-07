"""
ARES eBPF Instruction Set Specification
Comprehensive formalization of the Linux BPF instruction set.
Ref: https://www.kernel.org/doc/Documentation/networking/filter.txt
"""

import struct

class OpCode:
    # Classes
    BPF_LD    = 0x00
    BPF_LDX   = 0x01
    BPF_ST    = 0x02
    BPF_STX   = 0x03
    BPF_ALU   = 0x04
    BPF_JMP   = 0x05
    BPF_RET   = 0x06
    BPF_ALU64 = 0x07
    BPF_JMP32 = 0x06 # Overlaps with RET in modern BPF

    # Size
    BPF_W     = 0x00
    BPF_H     = 0x08
    BPF_B     = 0x10
    BPF_DW    = 0x18

    # Mode
    BPF_IMM   = 0x00
    BPF_ABS   = 0x20
    BPF_IND   = 0x40
    BPF_MEM   = 0x60
    BPF_LEN   = 0x80
    BPF_MSH   = 0xa0
    BPF_XADD  = 0xc0
    BPF_ATOMIC = 0xc0

    # ALU ops
    BPF_ADD   = 0x00
    BPF_SUB   = 0x10
    BPF_MUL   = 0x20
    BPF_DIV   = 0x30
    BPF_OR    = 0x40
    BPF_AND   = 0x50
    BPF_LSH   = 0x60
    BPF_RSH   = 0x70
    BPF_NEG   = 0x80
    BPF_MOD   = 0x90
    BPF_XOR   = 0xa0
    BPF_MOV   = 0xb0
    BPF_ARSH  = 0xc0
    BPF_END   = 0xd0

    # JMP ops
    BPF_JA    = 0x00
    BPF_JEQ   = 0x10
    BPF_JGT   = 0x20
    BPF_JGE   = 0x30
    BPF_JSET  = 0x40
    BPF_JNE   = 0x50
    BPF_JSGT  = 0x60
    BPF_JSGE  = 0x70
    BPF_CALL  = 0x80
    BPF_EXIT  = 0x90
    BPF_JLT   = 0xa0
    BPF_JLE   = 0xb0
    BPF_JSLT  = 0xc0
    BPF_JSLE  = 0xd0

    # Source
    BPF_K     = 0x00
    BPF_X     = 0x08

class BPFInstruction:
    __slots__ = ['opcode', 'dst', 'src', 'off', 'imm']
    
    def __init__(self, opcode, dst, src, off, imm):
        self.opcode = opcode
        self.dst = dst
        self.src = src
        self.off = off
        self.imm = imm

    def pack(self):
        """Standard 8-byte eBPF instruction encoding."""
        regs = (self.src << 4) | (self.dst & 0x0F)
        return struct.pack("<BBhi", self.opcode, regs, self.off, self.imm)

    def disassemble(self):
        """Human-readable representation for auditing."""
        # Simple disasm logic
        return f"OP:{self.opcode:02x} D:{self.dst} S:{self.src} O:{self.off} I:{self.imm}"

class RegisterMap:
    R0 = 0   # Return value
    R1 = 1   # Arg 1 / Context
    R2 = 2   # Arg 2
    R3 = 3   # Arg 3
    R4 = 4   # Arg 4
    R5 = 5   # Arg 5
    R6 = 6   # Callee-saved
    R7 = 7   # Callee-saved
    R8 = 8   # Callee-saved
    R9 = 9   # Callee-saved
    R10 = 10 # Stack Pointer (Read-only)
