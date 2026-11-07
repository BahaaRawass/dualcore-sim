"""Demonstrate all eight ALU controls and a connected single core."""
from dualcore_sim.alu import ALU
from dualcore_sim.assembler import assemble
from dualcore_sim.core import Core
from dualcore_sim.isa import ALU_OPS
from dualcore_sim.memory import DataMemory
from dualcore_sim.trace import format_record

for op in ALU_OPS:
    print(f"{op.name:3} A=7 B=2 -> {ALU().execute(7, 2, op)}")
memory = DataMemory()
memory.write(0, 7)
memory.write(1, 5)
core = Core(assemble("LOAD R1, 0\nLOAD R2, 1\nADD R3, R1, R2\nSTORE R3, 32\nHALT"))
for row in core.run(memory):
    print(format_record(row))
assert memory.read(32) == 12
