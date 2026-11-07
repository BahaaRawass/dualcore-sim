"""Byte-addressed data memory and deterministic shared-write arbitration."""

from collections.abc import Iterable

from .validation import bounded


class DataMemory:
    def __init__(self) -> None:
        self._cells = [0] * 256

    def read(self, address: int) -> int:
        return self._cells[bounded(address, 255, "memory address")]

    def write(self, address: int, value: int) -> None:
        bounded(address, 255, "memory address")
        if type(value) is not int:
            raise ValueError("memory value must be an integer")
        self._cells[address] = value & 255

    def snapshot(self) -> tuple[int, ...]:
        return tuple(self._cells)


class SharedMemory(DataMemory):
    def commit_writes(self, requests: Iterable[tuple[int, int, int]]) -> dict[int, bool]:
        """Commit (core_id, address, value) requests, lowest core ID first.

        All reads must already have happened. Different addresses both win;
        for the same address, Core 1's write is dropped without stalling it.
        Validate every request before changing any memory cell.
        """
        requests = list(requests)
        seen_cores = set()
        for core_id, address, value in requests:
            bounded(core_id, 1, "core ID")
            bounded(address, 255, "memory address")
            if type(value) is not int:
                raise ValueError("memory value must be an integer")
            if core_id in seen_cores:
                raise ValueError("each core may request at most one write per clock")
            seen_cores.add(core_id)
        occupied = set()
        accepted = {}
        for core_id, address, value in sorted(requests):
            accepted[core_id] = address not in occupied
            if accepted[core_id]:
                self.write(address, value)
                occupied.add(address)
        return accepted
