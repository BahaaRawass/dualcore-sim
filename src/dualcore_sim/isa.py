"""Single source of truth for opcode names, formats and operations."""

from dataclasses import dataclass
from enum import IntEnum


class Opcode(IntEnum):
    ADD = 0x0
    SUB = 0x1
    AND = 0x2
    OR = 0x3
    XOR = 0x4
    NOR = 0x5
    SLL = 0x6
    SRL = 0x7
    LOAD = 0x8
    STORE = 0x9
    LI = 0xA
    ADDI = 0xB
    JMP = 0xC
    BEQZ = 0xD
    # 0xE is deliberately reserved, so illegal-opcode handling is observable.
    HALT = 0xF


@dataclass(frozen=True)
class InstructionSpec:
    opcode: Opcode
    form: str
    syntax: str
    operation: str
    bonus: bool = False


SPECS = (
    InstructionSpec(Opcode.ADD, "R", "ADD Rd, Rs, Rt", "Rd = (Rs + Rt) & 255"),
    InstructionSpec(Opcode.SUB, "R", "SUB Rd, Rs, Rt", "Rd = (Rs - Rt) & 255"),
    InstructionSpec(Opcode.AND, "R", "AND Rd, Rs, Rt", "Rd = Rs & Rt"),
    InstructionSpec(Opcode.OR, "R", "OR Rd, Rs, Rt", "Rd = Rs | Rt"),
    InstructionSpec(Opcode.XOR, "R", "XOR Rd, Rs, Rt", "Rd = Rs ^ Rt"),
    InstructionSpec(Opcode.NOR, "R", "NOR Rd, Rs, Rt", "Rd = ~(Rs | Rt) & 255"),
    InstructionSpec(Opcode.SLL, "R", "SLL Rd, Rs, Rt", "Rd = (Rs << Rt) & 255; Rt >= 8 gives 0"),
    InstructionSpec(Opcode.SRL, "R", "SRL Rd, Rs, Rt", "Rd = Rs >> Rt; Rt >= 8 gives 0"),
    InstructionSpec(Opcode.LOAD, "I", "LOAD Rd, addr", "Rd = Memory[addr] at cycle start"),
    InstructionSpec(Opcode.STORE, "I", "STORE Rs, addr", "Memory[addr] = Rs if write wins arbitration"),
    InstructionSpec(Opcode.LI, "I", "LI Rd, imm", "Rd = imm", True),
    InstructionSpec(Opcode.ADDI, "I", "ADDI Rd, imm", "Rd = (old Rd + imm) & 255", True),
    InstructionSpec(Opcode.JMP, "J", "JMP target", "PC = absolute instruction index target", True),
    InstructionSpec(Opcode.BEQZ, "I", "BEQZ Rs, target", "PC = target if Rs == 0, else PC + 1", True),
    InstructionSpec(Opcode.HALT, "H", "HALT", "Stop this core; keep PC on HALT"),
)
SPEC_BY_OPCODE = {spec.opcode: spec for spec in SPECS}
ALU_OPS = tuple(Opcode(value) for value in range(8))
