"""Decode 16-bit words and reject illegal or noncanonical encodings."""

from dataclasses import dataclass

from .isa import Opcode, SPEC_BY_OPCODE
from .validation import bounded


@dataclass(frozen=True)
class DecodedInstruction:
    word: int
    opcode: Opcode
    form: str
    rd: int | None = None
    rs: int | None = None
    rt: int | None = None
    immediate: int | None = None


class Decoder:
    def decode(self, word: int) -> DecodedInstruction:
        bounded(word, 0xFFFF, "instruction word")
        try:
            opcode = Opcode(word >> 12)
        except ValueError as error:
            raise ValueError(f"invalid opcode 0x{word >> 12:X} in 0x{word:04X}") from error
        form = SPEC_BY_OPCODE[opcode].form
        reg = (word >> 9) & 7
        if form == "R":
            if word & 7:
                raise ValueError("R-format unused bits [2:0] must be zero")
            return DecodedInstruction(word, opcode, form, reg, (word >> 6) & 7, (word >> 3) & 7)
        if form == "I":
            if word & 0x100:
                raise ValueError("I-format reserved bit [8] must be zero")
            source = reg if opcode in (Opcode.STORE, Opcode.BEQZ, Opcode.ADDI) else None
            dest = reg if opcode in (Opcode.LOAD, Opcode.LI, Opcode.ADDI) else None
            return DecodedInstruction(word, opcode, form, dest, source, immediate=word & 255)
        if form == "J":
            if word & 0xF00:
                raise ValueError("J-format reserved bits [11:8] must be zero")
            return DecodedInstruction(word, opcode, form, immediate=word & 255)
        if word & 0xFFF:
            raise ValueError("HALT unused bits [11:0] must be zero")
        return DecodedInstruction(word, opcode, form)
