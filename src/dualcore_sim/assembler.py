"""Small two-pass assembler with absolute labels and a strict disassembler."""

import argparse
from pathlib import Path
import re

from .decoder import Decoder
from .isa import Opcode, SPEC_BY_OPCODE
from .validation import bounded


def _register(token: str) -> int:
    if not re.fullmatch(r"R[0-7]", token, flags=re.IGNORECASE):
        raise ValueError(f"invalid register {token!r}; expected R0..R7")
    return int(token[1])


def _number(token: str, labels: dict[str, int] | None = None) -> int:
    if labels is not None and token in labels:
        return bounded(labels[token], 255, "label target")
    try:
        value = int(token, 0) if token.lower().startswith(("0x", "0b")) else int(token, 10)
    except ValueError as error:
        raise ValueError(f"invalid number or undefined label {token!r}") from error
    return bounded(value, 255, "immediate/address/target")


def assemble(source: str) -> list[int]:
    labels: dict[str, int] = {}
    instructions: list[tuple[int, str]] = []
    for line_number, raw in enumerate(source.splitlines(), start=1):
        line = re.split(r"[;#]", raw, maxsplit=1)[0].strip()
        if not line:
            continue
        if ":" in line:
            label, line = (part.strip() for part in line.split(":", 1))
            if not re.fullmatch(r"[A-Za-z_]\w*", label) or label in labels:
                raise ValueError(f"line {line_number}: invalid or duplicate label {label!r}")
            labels[label] = len(instructions)
        if line:
            instructions.append((line_number, line))
    if not 1 <= len(instructions) <= 256:
        raise ValueError("program requires 1..256 instructions")
    for name, target in labels.items():
        if target >= len(instructions):
            raise ValueError(f"label {name!r} does not identify an instruction")

    words = []
    for line_number, line in instructions:
        try:
            parts = line.split(maxsplit=1)
            try:
                opcode = Opcode[parts[0].upper()]
            except KeyError as error:
                raise ValueError(f"unknown mnemonic {parts[0]!r}") from error
            args = [arg.strip() for arg in parts[1].split(",")] if len(parts) > 1 else []
            form = SPEC_BY_OPCODE[opcode].form
            expected = {"R": 3, "I": 2, "J": 1, "H": 0}[form]
            if len(args) != expected or any(not arg for arg in args):
                raise ValueError(f"{opcode.name} expects {expected} comma-separated operands")
            word = opcode << 12
            if form == "R":
                word |= _register(args[0]) << 9 | _register(args[1]) << 6 | _register(args[2]) << 3
            elif form == "I":
                branch_labels = labels if opcode == Opcode.BEQZ else None
                word |= _register(args[0]) << 9 | _number(args[1], branch_labels)
            elif form == "J":
                word |= _number(args[0], labels)
            Decoder().decode(word)
            words.append(word)
        except ValueError as error:
            raise ValueError(f"line {line_number}: {error}") from error
    return words


def disassemble(word: int) -> str:
    d = Decoder().decode(word)
    if d.form == "R":
        return f"{d.opcode.name} R{d.rd}, R{d.rs}, R{d.rt}"
    if d.form == "I":
        reg = d.rd if d.rd is not None else d.rs
        return f"{d.opcode.name} R{reg}, {d.immediate}"
    if d.form == "J":
        return f"{d.opcode.name} {d.immediate}"
    return "HALT"


def main() -> None:
    parser = argparse.ArgumentParser(description="Assemble text to one 16-bit hex word per line")
    parser.add_argument("source", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    args = parser.parse_args()
    try:
        words = assemble(args.source.read_text(encoding="utf-8"))
        result = "".join(f"{word:04X}\n" for word in words)
        if args.output:
            args.output.write_text(result, encoding="utf-8")
        else:
            print(result, end="")
    except (ValueError, OSError) as error:
        parser.error(str(error))


def disassemble_main() -> None:
    parser = argparse.ArgumentParser(description="Disassemble one 16-bit hex word per line")
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    try:
        for line in args.source.read_text(encoding="utf-8").splitlines():
            if line.strip():
                print(disassemble(int(line.strip(), 16)))
    except (ValueError, OSError) as error:
        parser.error(str(error))
