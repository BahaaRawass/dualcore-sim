# Dual-core implementation

Source: `src/dualcore_sim/system.py`. DualCoreSystem owns two Core instances and
one global clock counter. Both evaluate against old state before either commits.
There are no Python worker threads: simulation concurrency is an explicit clock
model, so repeated runs are deterministic and independent of host scheduling.

The production configuration shares one SharedMemory instance. The teaching
configuration shared=False is used only for the independent-execution milestone.
It gives the two cores different data-memory objects, while the clock schedule
and core implementation remain unchanged.

run(max_cycles) stops only when both cores halt. A halted core emits an idle
row during its peer's remaining cycles. A decode or fetch fault in either core
aborts the current cycle before memory or either core commits, although earlier
successful cycles remain in state. A runaway-limit error similarly leaves the
state reached at the last successful clock available for debugging.

The independent example ends with Core 0 R1=7, R3=12, PC=3, and Core 1 R1=20,
R3=17, PC=5. Core 0 halts in cycle 4 and Core 1 in cycle 5. Tests compare object
identity for every private component and check register values do not alias.
