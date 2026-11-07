"""Milestone 2: exhaustive ALU reference checks and connected single core."""

import pytest

from dualcore_sim.alu import ALU
from dualcore_sim.assembler import assemble
from dualcore_sim.core import Core
from dualcore_sim.isa import ALU_OPS, Opcode
from dualcore_sim.memory import DataMemory


@pytest.mark.parametrize("op", ALU_OPS)
def test_alu_exhaustive_unsigned_reference(op):
    # All 256 x 256 operand pairs for each of the eight operations.
    reference = {
        Opcode.ADD: lambda a, b: (a + b) % 256,
        Opcode.SUB: lambda a, b: (a - b) % 256,
        Opcode.AND: lambda a, b: a & b,
        Opcode.OR: lambda a, b: a | b,
        Opcode.XOR: lambda a, b: a ^ b,
        Opcode.NOR: lambda a, b: 255 - (a | b),
        Opcode.SLL: lambda a, b: (a * (2 ** b)) % 256,
        Opcode.SRL: lambda a, b: a // (2 ** b),
    }[op]
    alu = ALU()
    for a in range(256):
        for b in range(256):
            result = alu.execute(a, b, op)
            expected = reference(a, b)
            assert result.value == expected, (op, a, b)
            assert result.zero == (expected == 0)


@pytest.mark.parametrize("op,a,b,expected", [
    (Opcode.ADD, 255, 1, 0), (Opcode.SUB, 0, 1, 255),
    (Opcode.XOR, 170, 85, 255), (Opcode.XOR, 170, 170, 0),
    (Opcode.NOR, 0, 0, 255), (Opcode.NOR, 170, 85, 0),
    (Opcode.SLL, 129, 0, 129), (Opcode.SLL, 129, 8, 0),
    (Opcode.SRL, 255, 0, 255), (Opcode.SRL, 255, 255, 0),
])
def test_named_edge_cases(op, a, b, expected):
    assert ALU().execute(a, b, op).value == expected


@pytest.mark.parametrize("a,b,op", [(-1, 0, 0), (0, 256, 0), (0, 0, 8), (0, 0, True), (0, 0, 1.0)])
def test_alu_invalid_inputs(a, b, op):
    with pytest.raises(ValueError):
        ALU().execute(a, b, op)


def test_data_memory_mask_bounds_and_snapshot():
    memory = DataMemory()
    assert memory.snapshot() == (0,) * 256
    memory.write(0, -1)
    memory.write(255, 257)
    assert (memory.read(0), memory.read(255)) == (255, 1)
    for address in (-1, 256, True):
        with pytest.raises(ValueError):
            memory.read(address)
        with pytest.raises(ValueError):
            memory.write(address, 1)


def test_single_core_base_load_alu_store_halt():
    memory = DataMemory()
    memory.write(0, 7)
    memory.write(1, 5)
    core = Core(assemble("LOAD R1, 0\nLOAD R2, 1\nADD R3, R1, R2\nSTORE R3, 32\nHALT"))
    records = core.run(memory)
    assert core.registers.read(3) == memory.read(32) == 12
    assert core.pc.value == 4 and core.halted and len(records) == 5
    assert records[2]["registers_before"][3] == 0
    assert records[2]["registers_after"][3] == 12
    assert records[3]["memory_write"] == {"address": 32, "value": 12, "committed": True, "reason": "accepted"}
    before = (core.pc.value, core.registers.snapshot(), memory.snapshot())
    assert core.tick(memory)["status"] == "idle-halted"
    assert before == (core.pc.value, core.registers.snapshot(), memory.snapshot())


def test_read_before_write_and_evaluate_is_pure():
    core, memory = Core(assemble("ADD R1, R1, R1\nHALT")), DataMemory()
    core.registers.write(1, 129)
    pending = core.evaluate(memory)
    assert core.registers.read(1) == 129 and core.pc.value == 0
    core.commit(pending, 1)
    assert core.registers.read(1) == 2


def test_bonus_li_addi_taken_and_untaken_beqz_jmp():
    program = """
        LI R1, 255
        ADDI R1, 1
        BEQZ R1, zero
        LI R7, 99
    zero: LI R2, 1
        BEQZ R2, end
        JMP end
        LI R7, 88
    end: HALT
    """
    core = Core(assemble(program))
    rows = core.run(DataMemory())
    assert core.registers.snapshot() == (0, 0, 1, 0, 0, 0, 0, 0)
    assert [r["pc_before"] for r in rows] == [0, 1, 2, 4, 5, 6, 8]
    assert [r["branch_taken"] for r in rows] == [False, False, True, False, False, True, False]


def test_backward_branch_loop_terminates():
    core = Core(assemble("LI R0, 3\nloop: ADDI R0, 255\nBEQZ R0, end\nJMP loop\nend: HALT"))
    assert len(core.run(DataMemory())) == 10
    assert core.registers.read(0) == 0


def test_faults_and_runaway_limits():
    core = Core(assemble("JMP 0"))
    with pytest.raises(RuntimeError, match="max-cycle limit 5"):
        core.run(DataMemory(), 5)
    assert core.cycles == 5
    for limit in (0, -1, True):
        with pytest.raises(ValueError):
            core.run(DataMemory(), limit)
    with pytest.raises(ValueError, match="outside loaded program"):
        Core(assemble("LI R0, 0")).run(DataMemory())
    with pytest.raises(ValueError, match="invalid opcode"):
        Core([0xE000]).tick(DataMemory())
    with pytest.raises(ValueError, match="outside loaded program"):
        Core(assemble("JMP 255")).run(DataMemory())


def test_boundary_256_word_program_and_missing_halt():
    core = Core(assemble("LI R0, 0\n" * 255 + "HALT"))
    assert len(core.run(DataMemory(), 256)) == 256
    assert core.pc.value == 255
    core = Core(assemble("LI R0, 0\n" * 256))
    with pytest.raises(ValueError, match="outside loaded program"):
        core.run(DataMemory(), 257)
    assert core.pc.value == 256
