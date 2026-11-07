"""Reproducible demo scenarios; assembly examples are the program sources."""

from dataclasses import dataclass
from pathlib import Path

from .assembler import assemble
from .core import Core
from .memory import DataMemory
from .system import DualCoreSystem

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "examples"
ALU_EXPECTED = {"add": 175, "sub": 165, "and": 0, "or": 175,
                "xor": 175, "nor": 80, "sll": 64, "srl": 5}
SCENARIO_NAMES = tuple(f"alu_{op}" for op in ALU_EXPECTED) + (
    "single", "independent", "shared", "bonus_loop", "bonus_sync", "conflict",
)


def program(name: str) -> list[int]:
    return assemble((EXAMPLES / f"{name}.asm").read_text(encoding="utf-8"))


@dataclass
class Scenario:
    name: str
    machine: Core | DualCoreSystem
    memory: DataMemory | None
    expected_registers: dict[tuple[int, int], int]
    expected_memory: dict[int, int]
    expected_cycles: int
    summary: str

    @property
    def cores(self) -> tuple[Core, ...]:
        return (self.machine,) if isinstance(self.machine, Core) else self.machine.cores

    @property
    def halted(self) -> bool:
        return self.machine.halted

    def tick(self) -> list[dict]:
        if isinstance(self.machine, Core):
            return [self.machine.tick(self.memory)]
        return self.machine.tick()

    def validate(self, cycles: int) -> None:
        if cycles != self.expected_cycles or not self.halted:
            raise AssertionError(f"{self.name}: expected {self.expected_cycles} clocks and HALT; got {cycles}")
        for (core_id, reg), expected in self.expected_registers.items():
            actual = self.cores[core_id].registers.read(reg)
            if actual != expected:
                raise AssertionError(f"{self.name}: Core {core_id} R{reg}: expected {expected}, got {actual}")
        for address, expected in self.expected_memory.items():
            actual = self.memory.read(address)
            if actual != expected:
                raise AssertionError(f"{self.name}: M[{address}]: expected {expected}, got {actual}")

    def initial_state(self) -> dict:
        memories = [self.memory] if self.memory is not None else list(self.machine.memories)
        return {"name": self.name, "initial_registers": [core.registers.snapshot() for core in self.cores],
                "initial_memory": [{str(i): v for i, v in enumerate(memory.snapshot()) if v}
                                   for memory in memories],
                "program_words": [[f"{w:04X}" for w in core.instructions.words] for core in self.cores],
                "memory_mode": "shared" if isinstance(self.machine, DualCoreSystem) and self.machine.shared_memory is not None
                               else "private", "expected_cycles": self.expected_cycles}


def make_scenario(name: str) -> Scenario:
    if name.startswith("alu_") and name[4:] in ALU_EXPECTED:
        op = name[4:]
        memory = DataMemory()
        memory.write(0, 170)
        memory.write(1, 5)
        expected = ALU_EXPECTED[op]
        return Scenario(name, Core(program(name)), memory, {(0, 3): expected}, {32: expected}, 5,
                        f"{op.upper()}(170, 5) = {expected}")
    if name == "single":
        memory = DataMemory()
        memory.write(0, 7)
        memory.write(1, 5)
        return Scenario(name, Core(program("single_core")), memory, {(0, 3): 12}, {32: 12}, 5,
                        "Core 0 R3=12; M[32]=12")
    if name == "independent":
        machine = DualCoreSystem(program("independent_core0"), program("independent_core1"), shared=False)
        return Scenario(name, machine, None, {(0, 1): 7, (1, 1): 20, (0, 3): 12, (1, 3): 17}, {}, 5,
                        "Core 0 R3=12, PC=3; Core 1 R3=17, PC=5; registers are separate")
    if name == "shared":
        machine = DualCoreSystem(program("shared_core0"), program("shared_core1"))
        machine.shared_memory.write(0, 7)
        machine.shared_memory.write(1, 5)
        return Scenario(name, machine, machine.shared_memory, {(0, 3): 12, (1, 3): 17}, {32: 12, 33: 17}, 8,
                        "Base-only handoff: M[32]=12 -> Core 1 computes M[33]=17")
    if name == "bonus_loop":
        return Scenario(name, Core(program("bonus_loop")), DataMemory(), {(0, 0): 0}, {}, 10,
                        "LI/ADDI/BEQZ/JMP countdown: R0=3 -> 2 -> 1 -> 0")
    if name == "bonus_sync":
        machine = DualCoreSystem(program("sync_core0"), program("sync_core1"))
        return Scenario(name, machine, machine.shared_memory, {(1, 2): 13}, {32: 12, 33: 13, 240: 1}, 12,
                        "Ready-flag handoff: M[32]=12, M[240]=1, M[33]=13")
    if name == "conflict":
        machine = DualCoreSystem(program("conflict_core0"), program("conflict_core1"))
        return Scenario(name, machine, machine.shared_memory, {}, {42: 11}, 3,
                        "Write conflict: Core 0 wins M[42]=11; Core 1 write of 22 is dropped")
    raise ValueError(f"unknown scenario {name!r}; choose from {', '.join(SCENARIO_NAMES)}")
