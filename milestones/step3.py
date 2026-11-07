"""Run different programs with different PC paths and distinct R1 registers."""
from dualcore_sim.assembler import assemble
from dualcore_sim.system import DualCoreSystem
from dualcore_sim.trace import format_record

system = DualCoreSystem(
    assemble("LI R1, 7\nLI R2, 5\nADD R3, R1, R2\nHALT"),
    assemble("LI R1, 20\nJMP work\nLI R1, 99\nwork: LI R2, 3\nSUB R3, R1, R2\nHALT"),
    shared=False,
)
for row in system.run():
    print(format_record(row))
assert system.cores[0].registers.read(3) == 12
assert system.cores[1].registers.read(3) == 17
assert system.cores[0].registers is not system.cores[1].registers
print("Independent results: Core 0 R3=12; Core 1 R3=17.")
