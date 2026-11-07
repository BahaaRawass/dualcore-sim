"""Shared-memory producer/consumer with a ready flag, no timed delay padding."""
from dualcore_sim.assembler import assemble
from dualcore_sim.system import DualCoreSystem
from dualcore_sim.trace import format_record

system = DualCoreSystem(
    assemble("LI R1, 7\nLI R2, 5\nADD R3, R1, R2\nSTORE R3, 32\nLI R4, 1\nSTORE R4, 240\nHALT"),
    assemble("wait: LOAD R1, 240\nBEQZ R1, wait\nLOAD R2, 32\nADDI R2, 1\nSTORE R2, 33\nHALT"),
)
for row in system.run():
    print(format_record(row))
assert system.shared_memory.read(32) == 12
assert system.shared_memory.read(33) == 13
print("Shared handoff: result=12, ready=1, consumer result=13.")
