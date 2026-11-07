"""Per-core, immutable, word-addressed program memory."""

from collections.abc import Iterable

from .validation import bounded


class InstructionMemory:
    def __init__(self, words: Iterable[int]) -> None:
        self.words = tuple(bounded(word, 0xFFFF, "instruction word") for word in words)
        if not 1 <= len(self.words) <= 256:
            raise ValueError("instruction memory requires 1..256 words")

    def fetch(self, pc: int) -> int:
        bounded(pc, 256, "PC")
        if pc >= len(self.words):
            raise ValueError(f"instruction fetch outside loaded program: PC={pc}; missing HALT?")
        return self.words[pc]
