"""Combinational control unit: opcode in, explicit control signals out."""

from dataclasses import dataclass

from .isa import ALU_OPS, Opcode


@dataclass(frozen=True)
class ControlSignals:
    reg_write: bool = False
    mem_read: bool = False
    mem_write: bool = False
    alu_op: str = "-"
    alu_src: str = "-"
    writeback: str = "-"
    pc_select: str = "NEXT"
    halt: bool = False


CONTROL_TABLE = {
    op: ControlSignals(reg_write=True, alu_op=op.name, alu_src="REG", writeback="ALU")
    for op in ALU_OPS
}
CONTROL_TABLE.update({
    Opcode.LOAD: ControlSignals(reg_write=True, mem_read=True, writeback="MEM"),
    Opcode.STORE: ControlSignals(mem_write=True),
    Opcode.LI: ControlSignals(reg_write=True, writeback="IMM"),
    Opcode.ADDI: ControlSignals(reg_write=True, alu_op="ADD", alu_src="IMM", writeback="ALU"),
    Opcode.JMP: ControlSignals(pc_select="JUMP"),
    Opcode.BEQZ: ControlSignals(pc_select="ZERO"),
    Opcode.HALT: ControlSignals(pc_select="HOLD", halt=True),
})


class ControlUnit:
    def decode(self, opcode: Opcode | int) -> ControlSignals:
        if type(opcode) not in (int, Opcode):
            raise ValueError(f"invalid opcode: {opcode!r}")
        try:
            return CONTROL_TABLE[Opcode(opcode)]
        except (ValueError, KeyError, TypeError) as error:
            raise ValueError(f"invalid opcode: {opcode!r}") from error
