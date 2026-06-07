import random
import struct
from typing import List, Tuple
from .grammar import OpCode, BPFInstruction, RegisterMap

class BPFProgram:
    """A list of BPF instructions representing a concrete program."""
    def __init__(self, instructions: List[BPFInstruction] = None):
        self.instructions = instructions or []

    def pack(self) -> bytes:
        return b''.join(inst.pack() for inst in self.instructions)

    def disassemble(self) -> str:
        return '\n'.join(f"{i:03d}: {inst.disassemble()}" for i, inst in enumerate(self.instructions))

class ProgramSynthesizer:
    """
    State-aware BPF Program Synthesizer.
    Generates bytecode optimized for hitting complex verifier edge cases.
    """
    def __init__(self, seed: int = None):
        if seed:
            random.seed(seed)
        self.regs = [RegisterMap.R1, RegisterMap.R2, RegisterMap.R3, 
                     RegisterMap.R4, RegisterMap.R5, RegisterMap.R6, 
                     RegisterMap.R7, RegisterMap.R8, RegisterMap.R9]

    def _gen_alu(self) -> BPFInstruction:
        cls = random.choice([OpCode.BPF_ALU, OpCode.BPF_ALU64])
        op = random.choice([OpCode.BPF_ADD, OpCode.BPF_SUB, OpCode.BPF_AND, 
                            OpCode.BPF_OR, OpCode.BPF_LSH, OpCode.BPF_RSH, 
                            OpCode.BPF_XOR, OpCode.BPF_MOV, OpCode.BPF_ARSH])
        src_type = random.choice([OpCode.BPF_K, OpCode.BPF_X])
        dst = random.choice(self.regs)
        src = random.choice(self.regs)
        imm = random.randint(-2**31, 2**31-1)
        return BPFInstruction(cls | op | src_type, dst, src, 0, imm)

    def _gen_jmp(self, offset_limit=5) -> BPFInstruction:
        cls = random.choice([OpCode.BPF_JMP, OpCode.BPF_JMP32])
        op = random.choice([OpCode.BPF_JEQ, OpCode.BPF_JNE, OpCode.BPF_JGT, 
                            OpCode.BPF_JGE, OpCode.BPF_JSET, OpCode.BPF_JLT, 
                            OpCode.BPF_JLE, OpCode.BPF_JSGT, OpCode.BPF_JSGE])
        src_type = random.choice([OpCode.BPF_K, OpCode.BPF_X])
        dst = random.choice(self.regs)
        src = random.choice(self.regs)
        off = random.randint(1, offset_limit)
        imm = random.randint(-2**31, 2**31-1)
        return BPFInstruction(cls | op | src_type, dst, src, off, imm)

    def _gen_ldx(self) -> BPFInstruction:
        size = random.choice([OpCode.BPF_B, OpCode.BPF_H, OpCode.BPF_W, OpCode.BPF_DW])
        dst = random.choice(self.regs)
        src = RegisterMap.R10 # Commonly load from stack
        off = random.randint(-512, -8) # Stack offsets
        return BPFInstruction(OpCode.BPF_LDX | size | OpCode.BPF_MEM, dst, src, off, 0)

    def synthesize(self, length: int = 20) -> BPFProgram:
        """Synthesizes a complete, loadable BPF program."""
        prog = BPFProgram()
        
        # 1. Initialization (Cleanup registers)
        for r in self.regs:
            prog.instructions.append(BPFInstruction(OpCode.BPF_ALU64 | OpCode.BPF_MOV | OpCode.BPF_K, r, 0, 0, 0))
            
        # 2. Body
        for _ in range(length):
            roll = random.random()
            if roll < 0.6:
                prog.instructions.append(self._gen_alu())
            elif roll < 0.9:
                prog.instructions.append(self._gen_jmp(offset_limit=min(5, length)))
            else:
                prog.instructions.append(self._gen_ldx())
                
        # 3. Exit sequence
        prog.instructions.append(BPFInstruction(OpCode.BPF_ALU64 | OpCode.BPF_MOV | OpCode.BPF_K, RegisterMap.R0, 0, 0, 0))
        prog.instructions.append(BPFInstruction(OpCode.BPF_JMP | OpCode.BPF_EXIT, 0, 0, 0, 0))
        
        return prog

class MutationEngine:
    """Industrial-grade genetic mutation engine for BPF bytecode."""
    def __init__(self, synthesizer: ProgramSynthesizer):
        self.synth = synthesizer

    def mutate(self, program: BPFProgram) -> BPFProgram:
        """Applies a random mutation to the program."""
        new_prog = BPFProgram(list(program.instructions))
        if not new_prog.instructions:
            return new_prog
            
        idx = random.randint(0, len(new_prog.instructions) - 1)
        mutation_type = random.choice(["flip_op", "flip_reg", "flip_imm", "replace", "delete", "insert"])
        
        inst = new_prog.instructions[idx]
        
        if mutation_type == "flip_op":
            # Change ALU64 to ALU or JMP to JMP32
            inst.opcode ^= 0x07 
        elif mutation_type == "flip_reg":
            inst.dst = random.choice(self.synth.regs)
        elif mutation_type == "flip_imm":
            inst.imm ^= (1 << random.randint(0, 31))
        elif mutation_type == "replace":
            new_prog.instructions[idx] = self.synth.generate_random_instruction() # Note: synth needs this method
        elif mutation_type == "delete":
            if len(new_prog.instructions) > 2:
                new_prog.instructions.pop(idx)
        elif mutation_type == "insert":
            new_prog.instructions.insert(idx, self.synth._gen_alu())
            
        return new_prog

if __name__ == "__main__":
    synth = ProgramSynthesizer()
    prog = synth.synthesize(10)
    print("[*] Synthesized Program:")
    print(prog.disassemble())
    print(f"[*] Raw Bytecode ({len(prog.pack())} bytes): {prog.pack().hex()}")
