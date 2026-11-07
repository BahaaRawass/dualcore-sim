"""Single-core datapath: side-effect-free evaluation followed by edge commit."""

from dataclasses import asdict, dataclass
from collections.abc import Iterable

from .alu import ALU
from .assembler import disassemble
from .control import ControlSignals, ControlUnit
from .decoder import DecodedInstruction, Decoder
from .instruction_memory import InstructionMemory
from .isa import Opcode
from .memory import DataMemory
from .pc import ProgramCounter
from .registers import RegisterFile
from .validation import bounded


@dataclass(frozen=True)
class PendingInstruction:
    decoded: DecodedInstruction
    control: ControlSignals
    pc_before: int
    pc_after: int
    registers_before: tuple[int, ...]
    register_write: tuple[int, int] | None
    memory_read: tuple[int, int] | None
    memory_write: tuple[int, int] | None
    alu: dict | None
    branch_taken: bool


class Core:
    def __init__(self, program: Iterable[int], core_id: int = 0) -> None:
        self.core_id = bounded(core_id, 1, "core ID")
        self.pc = ProgramCounter()
        self.registers = RegisterFile()
        self.instructions = InstructionMemory(program)
        self.decoder = Decoder()
        self.control = ControlUnit()
        self.alu = ALU()
        self.halted = False
        self.cycles = 0

    def evaluate(self, memory: DataMemory) -> PendingInstruction | None:
        """Read old state and calculate requests; never mutate hardware here."""
        if self.halted:
            return None
        d = self.decoder.decode(self.instructions.fetch(self.pc.value))
        c = self.control.decode(d.opcode)
        reg_write = mem_read = mem_write = alu_trace = None
        result = None
        if c.alu_op != "-":
            a = self.registers.read(d.rs)
            b = d.immediate if c.alu_src == "IMM" else self.registers.read(d.rt)
            alu_result = self.alu.execute(a, b, Opcode[c.alu_op])
            result = alu_result.value
            alu_trace = {"a": a, "b": b, "control": c.alu_op,
                         "result": result, "zero": alu_result.zero}
        if c.mem_read:
            result = memory.read(d.immediate)
            mem_read = (d.immediate, result)
        if c.mem_write:
            mem_write = (d.immediate, self.registers.read(d.rs))
        if c.writeback == "IMM":
            result = d.immediate
        if c.reg_write:
            reg_write = (d.rd, result)

        branch_taken = c.pc_select == "JUMP" or (
            c.pc_select == "ZERO" and self.registers.read(d.rs) == 0
        )
        if c.halt:
            next_pc = self.pc.value
        elif branch_taken:
            next_pc = d.immediate
        else:
            next_pc = self.pc.value + 1
        bounded(next_pc, 256, "next PC")
        return PendingInstruction(d, c, self.pc.value, next_pc,
                                  self.registers.snapshot(), reg_write, mem_read,
                                  mem_write, alu_trace, branch_taken)

    def commit(self, pending: PendingInstruction | None, cycle: int,
               write_committed: bool = True) -> dict:
        """Apply one prepared instruction and return its complete trace record."""
        self.cycles += 1
        if pending is None:
            return {"cycle": cycle, "core": self.core_id, "status": "idle-halted",
                    "pc_before": self.pc.value, "pc_after": self.pc.value,
                    "instruction": "(halted)", "word": None, "decoded": None,
                    "control": None, "registers_before": self.registers.snapshot(),
                    "registers_after": self.registers.snapshot(), "register_write": None,
                    "memory_read": None, "memory_write": None, "alu": None,
                    "branch_taken": False, "halted": True}
        if pending.register_write:
            self.registers.write(*pending.register_write)
        if pending.control.halt:
            self.halted = True
        elif pending.branch_taken:
            self.pc.jump(pending.pc_after)
        else:
            self.pc.advance()
        d = pending.decoded
        decoded = asdict(d)
        decoded["opcode"] = d.opcode.name
        memory_write = None
        if pending.memory_write:
            address, value = pending.memory_write
            memory_write = {"address": address, "value": value,
                            "committed": write_committed,
                            "reason": "accepted" if write_committed else "Core 0 priority"}
        return {"cycle": cycle, "core": self.core_id, "status": "executed",
                "pc_before": pending.pc_before, "pc_after": self.pc.value,
                "instruction": disassemble(d.word), "word": f"{d.word:04X}",
                "decoded": decoded, "control": asdict(pending.control),
                "registers_before": pending.registers_before,
                "registers_after": self.registers.snapshot(),
                "register_write": pending.register_write, "memory_read": pending.memory_read,
                "memory_write": memory_write, "alu": pending.alu,
                "branch_taken": pending.branch_taken, "halted": self.halted}

    def tick(self, memory: DataMemory) -> dict:
        pending = self.evaluate(memory)
        if pending and pending.memory_write:
            memory.write(*pending.memory_write)
        return self.commit(pending, self.cycles + 1)

    def run(self, memory: DataMemory, max_cycles: int = 1000) -> list[dict]:
        if type(max_cycles) is not int or max_cycles < 1:
            raise ValueError("max_cycles must be a positive integer")
        records = []
        for _ in range(max_cycles):
            if self.halted:
                return records
            records.append(self.tick(memory))
        if not self.halted:
            raise RuntimeError(f"Core {self.core_id}: max-cycle limit {max_cycles} reached at PC={self.pc.value}")
        return records
