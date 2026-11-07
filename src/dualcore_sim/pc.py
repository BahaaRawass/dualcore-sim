"""Instruction-index PC, independent of the 8-bit data path."""

from .validation import bounded


class ProgramCounter:
    def __init__(self) -> None:
        self._value = 0

    @property
    def value(self) -> int:
        return self._value

    def advance(self) -> None:
        # 256 is a sentinel: falling off instruction 255 must fault, not wrap.
        self._value = bounded(self._value + 1, 256, "next PC")

    def jump(self, target: int) -> None:
        self._value = bounded(target, 255, "jump target")
