"""Milestone 1: datapath interfaces, encoding and control before execution."""

import pytest

from dualcore_sim.assembler import assemble, disassemble
from dualcore_sim.control import ControlUnit
from dualcore_sim.decoder import Decoder
from dualcore_sim.instruction_memory import InstructionMemory
from dualcore_sim.isa import ALU_OPS, Opcode, SPECS
from dualcore_sim.pc import ProgramCounter
from dualcore_sim.registers import RegisterFile


def test_pc_independence_and_bounds():
    a, b = ProgramCounter(), ProgramCounter()
    a.advance()
    assert (a.value, b.value) == (1, 0)
    a.jump(255)
    a.advance()
    assert a.value == 256
    with pytest.raises(ValueError):
        a.advance()
    for target in (-1, 256, True):
        with pytest.raises(ValueError):
            a.jump(target)


def test_register_ports_mask_enable_and_no_alias():
    a, b = RegisterFile(), RegisterFile()
    for i in range(8):
        a.write(i, 256 + i)
    a.write(0, -1)
    a.write(1, 99, enable=False)
    assert a.read_pair(0, 1) == (255, 1)
    assert b.snapshot() == (0,) * 8
    assert a.snapshot() == (255, 1, 2, 3, 4, 5, 6, 7)
    for index in (-1, 8, True):
        with pytest.raises(ValueError):
            a.read(index)
        with pytest.raises(ValueError):
            a.write(index, 0)


def test_instruction_memory():
    source = [0xF000]
    memory = InstructionMemory(source)
    source[0] = 0
    assert memory.fetch(0) == 0xF000
    for pc in (-1, 1, 256):
        with pytest.raises(ValueError):
            memory.fetch(pc)
    for program in ([], [0] * 257, [-1], [65536], [True]):
        with pytest.raises(ValueError):
            InstructionMemory(program)


@pytest.mark.parametrize("text,word", [
    ("ADD R1, R2, R3", 0x0298), ("LOAD R3, 0xA5", 0x86A5),
    ("STORE R2, 0xF0", 0x94F0), ("LI R7, 255", 0xAEFF),
    ("ADDI R1, 1", 0xB201), ("JMP 42", 0xC02A),
    ("BEQZ R2, 5", 0xD405), ("HALT", 0xF000),
])
def test_worked_encodings(text, word):
    assert assemble(text) == [word]
    assert assemble(disassemble(word)) == [word]


@pytest.mark.parametrize("opcode", ALU_OPS)
def test_all_r_fields_and_controls(opcode):
    d = Decoder().decode((opcode << 12) | (7 << 9) | (6 << 6) | (5 << 3))
    assert (d.rd, d.rs, d.rt) == (7, 6, 5)
    c = ControlUnit().decode(opcode)
    assert c.reg_write and c.alu_op == opcode.name and c.writeback == "ALU"
    assert not c.mem_read and not c.mem_write and not c.halt


@pytest.mark.parametrize("opcode,expected", [
    (Opcode.LOAD, (True, True, False, "-", "-", "MEM", "NEXT", False)),
    (Opcode.STORE, (False, False, True, "-", "-", "-", "NEXT", False)),
    (Opcode.LI, (True, False, False, "-", "-", "IMM", "NEXT", False)),
    (Opcode.ADDI, (True, False, False, "ADD", "IMM", "ALU", "NEXT", False)),
    (Opcode.JMP, (False, False, False, "-", "-", "-", "JUMP", False)),
    (Opcode.BEQZ, (False, False, False, "-", "-", "-", "ZERO", False)),
    (Opcode.HALT, (False, False, False, "-", "-", "-", "HOLD", True)),
])
def test_non_alu_controls(opcode, expected):
    from dataclasses import astuple
    assert astuple(ControlUnit().decode(opcode)) == expected


@pytest.mark.parametrize("word", [0xE000, 0x0001, 0x8100, 0xC100, 0xF001, -1, 65536])
def test_invalid_encoding(word):
    with pytest.raises(ValueError):
        Decoder().decode(word)


@pytest.mark.parametrize("opcode", [-1, 14, 16, True, "ADD", 1.0])
def test_invalid_control_opcode(opcode):
    with pytest.raises(ValueError):
        ControlUnit().decode(opcode)


def test_labels_and_roundtrip_all_instructions():
    source = "start: LI R0, 1\nBEQZ R0, end\nJMP start\nend: HALT"
    assert assemble(source) == [0xA001, 0xD003, 0xC000, 0xF000]
    for spec in SPECS:
        sample = spec.syntax.replace("Rd", "R7").replace("Rs", "R6").replace("Rt", "R5")
        sample = sample.replace("addr", "255").replace("imm", "0").replace("target", "2")
        words = assemble(sample)
        assert assemble(disassemble(words[0])) == words


@pytest.mark.parametrize("source", [
    "", "ADD R8, R0, R1", "LOAD R0, 256", "LI R0, -1", "JMP missing",
    "JMP 256", "HALT R0", "NOPE", "x: HALT\nx: HALT", "1x: HALT",
    "ADD R0 R1 R2", "LI R0,", "HALT\nend:", "HALT\n" * 257,
])
def test_assembler_errors(source):
    with pytest.raises(ValueError):
        assemble(source)
