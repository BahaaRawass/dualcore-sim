"""A common clock driving two independently owned core datapaths."""

from collections.abc import Iterable

from .core import Core
from .memory import DataMemory, SharedMemory


class DualCoreSystem:
    def __init__(self, program0: Iterable[int], program1: Iterable[int], *, shared: bool = True) -> None:
        self.cores = (Core(program0, 0), Core(program1, 1))
        if type(shared) is not bool:
            raise ValueError("shared must be boolean")
        self.shared_memory = SharedMemory() if shared else None
        # Private memory is an explicit milestone-3 teaching mode.
        self.memories = ((self.shared_memory, self.shared_memory) if shared
                         else (DataMemory(), DataMemory()))
        self.cycle = 0

    @property
    def halted(self) -> bool:
        return all(core.halted for core in self.cores)

    def tick(self) -> list[dict]:
        # Evaluate both before any commit. A fault cannot partially advance a peer.
        pending = [core.evaluate(memory) for core, memory in zip(self.cores, self.memories)]
        accepted = {}
        if self.shared_memory is not None:
            requests = [(core.core_id, *instruction.memory_write)
                        for core, instruction in zip(self.cores, pending)
                        if instruction and instruction.memory_write]
            accepted = self.shared_memory.commit_writes(requests)
        else:
            for instruction, memory in zip(pending, self.memories):
                if instruction and instruction.memory_write:
                    memory.write(*instruction.memory_write)
        self.cycle += 1
        return [core.commit(instruction, self.cycle, accepted.get(core.core_id, True))
                for core, instruction in zip(self.cores, pending)]

    def run(self, max_cycles: int = 1000) -> list[dict]:
        if type(max_cycles) is not int or max_cycles < 1:
            raise ValueError("max_cycles must be a positive integer")
        records = []
        for _ in range(max_cycles):
            if self.halted:
                return records
            records.extend(self.tick())
        if not self.halted:
            pcs = [core.pc.value for core in self.cores]
            raise RuntimeError(f"dual core: max-cycle limit {max_cycles} reached; PCs={pcs}")
        return records
