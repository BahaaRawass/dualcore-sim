"""Combinational 8-bit arithmetic/logic unit, with an observational zero flag."""

from dataclasses import dataclass

from .isa import ALU_OPS, Opcode
from .validation import bounded


@dataclass(frozen=True)
class ALUResult:
    value: int
    zero: bool


class ALU:
    def execute(self, a: int, b: int, control: Opcode | int) -> ALUResult:
        bounded(a, 255, "ALU input A")
        bounded(b, 255, "ALU input B")
        if type(control) not in (int, Opcode) or control not in ALU_OPS:
            raise ValueError(f"invalid ALU control: {control!r}")
        operation = Opcode(control)
        if operation == Opcode.ADD:
            raw = a + b
        elif operation == Opcode.SUB:
            raw = a - b
        elif operation == Opcode.AND:
            raw = a & b
        elif operation == Opcode.OR:
            raw = a | b
        elif operation == Opcode.XOR:
            raw = a ^ b
        elif operation == Opcode.NOR:
            raw = ~(a | b)
        elif operation == Opcode.SLL:
            raw = 0 if b >= 8 else a << b
        else:  # SRL: unsigned inputs guarantee a logical right shift.
            raw = 0 if b >= 8 else a >> b
        value = raw & 0xFF
        return ALUResult(value, value == 0)
