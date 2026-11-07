"""Milestone 3: independent datapaths driven by a common explicit clock."""
import pytest

from dualcore_sim.assembler import assemble
from dualcore_sim.system import DualCoreSystem


def test_every_component_has_a_distinct_identity():
    system = DualCoreSystem(assemble("HALT"), assemble("HALT"), shared=False)
    a, b = system.cores
    for component in ("pc", "registers", "instructions", "decoder", "control", "alu"):
        assert getattr(a, component) is not getattr(b, component)
    assert system.memories[0] is not system.memories[1]
    for index in range(8):
        a.registers.write(index, index + 1)
    assert b.registers.snapshot() == (0,) * 8


def test_independent_programs_pcs_registers_and_halt():
    system = DualCoreSystem(
        assemble("LI R1, 7\nLI R2, 5\nADD R3, R1, R2\nHALT"),
        assemble("LI R1, 20\nJMP work\nLI R1, 99\nwork: LI R2, 3\nSUB R3, R1, R2\nHALT"),
        shared=False,
    )
    rows = system.run()
    assert system.cycle == 5
    assert (system.cores[0].pc.value, system.cores[1].pc.value) == (3, 5)
    assert system.cores[0].registers.snapshot()[1:4] == (7, 5, 12)
    assert system.cores[1].registers.snapshot()[1:4] == (20, 3, 17)
    assert rows[-2]["status"] == "idle-halted"
    assert rows[-1]["instruction"] == "HALT"
    assert len(rows) == 10


def test_private_data_memory_isolation():
    system = DualCoreSystem(assemble("STORE R1, 10\nHALT"), assemble("LOAD R1, 10\nHALT"), shared=False)
    system.cores[0].registers.write(1, 99)
    system.run()
    assert system.memories[0].read(10) == 99
    assert system.memories[1].read(10) == 0
    assert system.cores[1].registers.read(1) == 0


def test_fault_on_peer_does_not_partially_commit_cycle():
    system = DualCoreSystem(assemble("LI R0, 99\nHALT"), [0xE000])
    with pytest.raises(ValueError, match="invalid opcode"):
        system.tick()
    assert system.cycle == 0
    assert system.cores[0].registers.read(0) == system.cores[0].pc.value == 0


def test_dual_runaway_and_limit_validation():
    system = DualCoreSystem(assemble("HALT"), assemble("JMP 0"))
    with pytest.raises(RuntimeError, match="max-cycle limit 4"):
        system.run(4)
    assert system.cores[0].halted and not system.cores[1].halted
    assert system.cycle == 4
    for limit in (0, -1, True):
        with pytest.raises(ValueError):
            system.run(limit)
