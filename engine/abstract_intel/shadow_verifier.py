from z3 import *
from typing import Dict, List, Optional, Tuple

class RegisterState:
    """Concrete model of a single BPF register's abstract state."""
    def __init__(self, name: str):
        self.name = name
        # Abstract bounds (Unsigned 64-bit)
        self.umax = BitVec(f'{name}_umax', 64)
        self.umin = BitVec(f'{name}_umin', 64)
        # Abstract bounds (Signed 64-bit)
        self.smax = BitVec(f'{name}_smax', 64)
        self.smin = BitVec(f'{name}_smin', 64)
        # TNum knowledge
        self.t_val = BitVec(f'{name}_tval', 64)
        self.t_mask = BitVec(f'{name}_tmask', 64)

class ShadowVerifier:
    """
    ARES High-Fidelity Shadow Verifier.
    Implements formal verification of register state transitions and 
    detects 'Belief Divergence' between the verifier and hardware.
    """
    def __init__(self):
        self.solver = Solver()
        self.registers = {f'R{i}': RegisterState(f'R{i}') for i in range(11)}

    def check_belief_divergence(self, reg_name: str, concrete_val: int, verifier_state: Dict[str, int]) -> Dict:
        """
        Formally proves if a specific hardware value contradicts the verifier's mental model.
        Verification Condition (VC): exists val s.t. val == concrete_val AND val NOT IN verifier_bounds
        """
        self.solver.reset()
        
        # Hardware reality
        hw_val = BitVecVal(concrete_val, 64)
        
        # Verifier beliefs
        v_umin = BitVecVal(verifier_state.get('umin', 0), 64)
        v_umax = BitVecVal(verifier_state.get('umax', float('inf')), 64)
        v_smin = BitVecVal(verifier_state.get('smin', -2**63), 64)
        v_smax = BitVecVal(verifier_state.get('smax', 2**63-1), 64)
        v_tval = BitVecVal(verifier_state.get('tval', 0), 64)
        v_tmask = BitVecVal(verifier_state.get('tmask', 0xFFFFFFFFFFFFFFFF), 64)

        # 1. Unsigned boundary check
        u_overflow = UGT(hw_val, v_umax)
        u_underflow = ULT(hw_val, v_umin)
        
        # 2. Signed boundary check
        s_overflow = hw_val > v_smax
        s_underflow = hw_val < v_smin
        
        # 3. TNum knowledge check (Bit-level consistency)
        # x is consistent with TNum(v, m) if (x & ~m) == v
        t_inconsistent = (hw_val & ~v_tmask) != v_tval

        # Find any divergence
        self.solver.add(Or(u_overflow, u_underflow, s_overflow, s_underflow, t_inconsistent))
        
        if self.solver.check() == sat:
            return {
                "status": "DIVERGENT",
                "register": reg_name,
                "hardware_val": concrete_val,
                "verifier_state": verifier_state,
                "reason": "Hardware value violates verifier logic constraints."
            }
        
        return {"status": "CONSISTENT"}

    def prove_alu_truncation_safety(self, val_64: int) -> bool:
        """
        Models 64-to-32 bit truncation (ALU32) and checks for sign-extension escapes.
        Commonly used to verify bugs where high 32 bits influence signedness of lower 32.
        """
        self.solver.reset()
        
        x = BitVecVal(val_64, 64)
        # Concrete 32-bit truncation
        x_32 = Extract(31, 0, x)
        
        # Verifier logic: does it correctly track that the 32-bit result is positive?
        # If x == 0x1_00000001, x_32 == 1.
        # But if verifier logic incorrectly sign-extends the truncated 32 bits into a 64-bit track...
        pred_val_64 = SignExtend(32, x_32)
        
        # Violation: Predicted 64rd bit value doesn't match the 64-bit register after a 'MOV32'
        self.solver.add(pred_val_64 != x) # Search for mismatch
        
        return self.solver.check() == sat

    def verify_path_invariant(self, pre_cond: List[BoolRef], post_cond: BoolRef) -> bool:
        """
        Uses SMT to prove that a specific BPF block preserves a safety invariant.
        Formal Proof of Path Safety.
        """
        self.solver.reset()
        for cond in pre_cond:
            self.solver.add(cond)
            
        # We want to find a case where Pre is TRUE but Post is FALSE
        self.solver.add(Not(post_cond))
        
        # If UNSAT, then Pre => Post is always TRUE (Safety Proven)
        return self.solver.check() == unsat

    def get_cvss_score(self, divergence_type: str) -> float:
        """Calculates severity for identified logic divergences."""
        severity_map = {
            "RANGE_TRACKING": 7.8,
            "TNUM_MISMATCH": 8.4,
            "SIGN_EXTENSION": 9.3
        }
        return severity_map.get(divergence_type, 7.0)

if __name__ == "__main__":
    sv = ShadowVerifier()
    # Test case: Verifier thinks reg is [0, 100], but hardware is 200
    v_state = {"umin": 0, "umax": 100, "smin": 0, "smax": 100}
    res = sv.check_belief_divergence("R1", 200, v_state)
    print(f"[*] Audit R1: {res['status']}")
    if res['status'] == 'DIVERGENT':
        print(f"    Target Found: Hardware val {res['hardware_val']} exceeds {res['verifier_state']['umax']}")
