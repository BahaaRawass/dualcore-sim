"""Eight 8-bit registers, two read ports and one enabled write port."""

from .validation import bounded


class RegisterFile:
    def __init__(self) -> None:
        self._values = [0] * 8

    def read(self, index: int) -> int:
        return self._values[bounded(index, 7, "register")]

    def read_pair(self, rs: int, rt: int) -> tuple[int, int]:
        return self.read(rs), self.read(rt)

    def write(self, index: int, value: int, enable: bool = True) -> None:
        bounded(index, 7, "register")
        if type(value) is not int:
            raise ValueError("register value must be an integer")
        if type(enable) is not bool:
            raise ValueError("write enable must be boolean")
        if enable:
            self._values[index] = value & 0xFF

    def snapshot(self) -> tuple[int, ...]:
        return tuple(self._values)
