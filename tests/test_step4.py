"""Milestone 4: shared visibility, conflict semantics and synchronization."""
import pytest

from dualcore_sim.assembler import assemble
from dualcore_sim.memory import SharedMemory
from dualcore_sim.system import DualCoreSystem


def test_shared_memory_identity():
    system = DualCoreSystem(assemble("HALT"), assemble("HALT"))
    assert system.memories[0] is system.memories[1] is system.shared_memory
    assert system.cores[0].registers is not system.cores[1].registers


@pytest.mark.parametrize("writer", [0, 1])
def test_same_cycle_read_sees_old_data_and_next_cycle_sees_new(writer):
    programs = [assemble("LOAD R1, 42\nLOAD R2, 42\nHALT")] * 2
    programs[writer] = assemble("STORE R1, 42\nHALT")
    system = DualCoreSystem(*programs)
    system.shared_memory.write(42, 9)
    system.cores[writer].registers.write(1, 77)
    system.run()
    reader = system.cores[1 - writer]
    assert reader.registers.read_pair(1, 2) == (9, 77)


def test_simultaneous_reads():
    system = DualCoreSystem(assemble("LOAD R1, 255\nHALT"), assemble("LOAD R2, 255\nHALT"))
    system.shared_memory.write(255, 200)
    system.run()
    assert system.cores[0].registers.read(1) == system.cores[1].registers.read(2) == 200


def test_same_address_conflict_core0_wins_and_both_advance():
    system = DualCoreSystem(assemble("STORE R1, 42\nHALT"), assemble("STORE R1, 42\nHALT"))
    system.cores[0].registers.write(1, 11)
    system.cores[1].registers.write(1, 22)
    rows = system.tick()
    assert system.shared_memory.read(42) == 11
    assert [core.pc.value for core in system.cores] == [1, 1]
    assert rows[0]["memory_write"]["committed"]
    assert not rows[1]["memory_write"]["committed"]
    assert rows[1]["memory_write"]["reason"] == "Core 0 priority"


def test_distinct_address_writes_both_commit():
    system = DualCoreSystem(assemble("STORE R1, 42\nHALT"), assemble("STORE R1, 43\nHALT"))
    system.cores[0].registers.write(1, 11)
    system.cores[1].registers.write(1, 22)
    system.run()
    assert (system.shared_memory.read(42), system.shared_memory.read(43)) == (11, 22)


def test_arbitration_input_order_and_validation_are_atomic():
    memory = SharedMemory()
    assert memory.commit_writes([(1, 9, 22), (0, 9, 11)]) == {0: True, 1: False}
    assert memory.read(9) == 11
    before = memory.snapshot()
    for requests in ([(0, 9, 99), (1, 256, 1)], [(0, 0, 1), (0, 1, 2)], [(2, 0, 1)]):
        with pytest.raises(ValueError):
            memory.commit_writes(requests)
        assert memory.snapshot() == before


def test_peer_fault_cannot_commit_a_store():
    system = DualCoreSystem(assemble("STORE R1, 10\nHALT"), [0xE000])
    system.cores[0].registers.write(1, 99)
    with pytest.raises(ValueError):
        system.tick()
    assert system.shared_memory.read(10) == 0 and system.cycle == 0


def test_base_only_shared_handoff():
    system = DualCoreSystem(
        assemble("LOAD R1, 0\nLOAD R2, 1\nADD R3, R1, R2\nSTORE R3, 32\nHALT"),
        assemble("LOAD R1, 1\nADD R0, R0, R0\nADD R0, R0, R0\nADD R0, R0, R0\nLOAD R2, 32\nADD R3, R2, R1\nSTORE R3, 33\nHALT"),
    )
    system.shared_memory.write(0, 7)
    system.shared_memory.write(1, 5)
    system.run()
    assert (system.shared_memory.read(32), system.shared_memory.read(33)) == (12, 17)


def test_ready_flag_sync_waits_then_consumes_result():
    system = DualCoreSystem(
        assemble("LI R1, 7\nLI R2, 5\nADD R3, R1, R2\nSTORE R3, 32\nLI R4, 1\nSTORE R4, 240\nHALT"),
        assemble("wait: LOAD R1, 240\nBEQZ R1, wait\nLOAD R2, 32\nADDI R2, 1\nSTORE R2, 33\nHALT"),
    )
    rows = system.run()
    assert (system.shared_memory.read(32), system.shared_memory.read(33), system.shared_memory.read(240)) == (12, 13, 1)
    consumer = [r for r in rows if r["core"] == 1]
    assert sum(r["branch_taken"] for r in consumer) == 3
    assert system.cycle == 12
    flag_write = next(r["cycle"] for r in rows if r["memory_write"] and r["memory_write"]["address"] == 240)
    result_read = next(r["cycle"] for r in consumer if r["memory_read"] and r["memory_read"][0] == 32)
    assert result_read > flag_write
