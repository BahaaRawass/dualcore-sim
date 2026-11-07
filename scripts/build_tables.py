"""Derive documentation tables from the same ISA/control metadata as execution."""
from pathlib import Path

from dualcore_sim.control import CONTROL_TABLE
from dualcore_sim.isa import SPECS

DOCS = Path(__file__).resolve().parents[1] / "docs"


def main():
    isa = ["# Instruction-set specification", "", "Generated from `src/dualcore_sim/isa.py`.", "",
           "| Opcode | Mnemonic / syntax | Format | Operation / behavior | Bonus |",
           "| --- | --- | --- | --- | --- |"]
    for s in SPECS:
        operation = s.operation.replace("|", "&#124;")
        isa.append(f"| {int(s.opcode):04b} | {s.syntax} | {s.form} | {operation} | {'BONUS' if s.bonus else 'Base'} |")
    isa.extend(["", "Opcode 1110 (E) is reserved and raises a clear error.", "",
                "All registers/data are unsigned bytes. Arithmetic wraps modulo 256;",
                "there are no overflow exceptions, carry flags or signed arithmetic.",
                "Logical shifts use the full unsigned Rt value, without masking it to three bits.",
                "Amounts 8..255 produce zero; a zero shift leaves the operand unchanged.",
                "NOR is complemented and then masked to 8 bits.", "",
                "LI and ADDI accept unsigned immediate bytes. JMP and BEQZ use absolute",
                "instruction indices 0..255 (not byte offsets or relative displacements).",
                "BEQZ directly compares its source register with zero; it does not depend",
                "on a previous ALU flag. HALT stops only its own core and holds its PC.", ""])
    (DOCS / "02_isa.md").write_text("\n".join(isa), encoding="utf-8")
    control = ["# Control-unit design", "", "Generated from `src/dualcore_sim/control.py`.", "",
               "| Opcode | Instruction | RegWrite | MemRead | MemWrite | ALUOp | ALUSrc | Writeback | PCSelect | HaltFlag |",
               "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for s in SPECS:
        c = CONTROL_TABLE[s.opcode]
        control.append(f"| {int(s.opcode):04b} | {s.opcode.name} | {int(c.reg_write)} | {int(c.mem_read)} | {int(c.mem_write)} | {c.alu_op} | {c.alu_src} | {c.writeback} | {c.pc_select} | {int(c.halt)} |")
    control.extend(["", "A dash means that the component is unused. NEXT selects PC+1, JUMP",
                    "selects the immediate target, ZERO selects the target only when Rs=0,",
                    "and HOLD leaves the PC unchanged. For memory instructions the immediate",
                    "directly drives the address port; no address addition is needed.", "",
                    "The core evaluates these signals to choose ALU operands, memory requests,",
                    "writeback and next PC. MemWrite is a request; arbitration determines whether",
                    "it commits. There are no stalls or pipeline stages in this model.", ""])
    (DOCS / "06_control_unit.md").write_text("\n".join(control), encoding="utf-8")
    print("Generated ISA and control tables from code metadata.")


if __name__ == "__main__":
    main()
