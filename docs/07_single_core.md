# Single-core implementation

Source: `src/dualcore_sim/core.py`. Each Core constructs its own PC, registers,
instruction memory, decoder, control unit and ALU. Data memory is passed into
the clock method, allowing the exact same core to be used alone or in a pair.

`evaluate(memory)` fetches at the old PC, decodes the instruction and obtains
control signals. It reads source operands, computes an ALU result or memory
read, selects writeback and calculates the next PC. It returns an immutable
PendingInstruction containing requests, old register values and trace details.
It changes no hardware state. `commit(pending, cycle)` updates the one register
write port, next PC and halt state and produces the trace record. `tick` wraps
both phases for a standalone core; `run` stops at HALT or a maximum clock count.

Fetch/decode errors are reported immediately. A branch to an unloaded address
fails on its next fetch. PC=256 is a sentinel reached only by falling through
instruction 255; it faults on the next fetch instead of wrapping. A HALT at
instruction 255 remains valid and keeps PC=255. Calling tick on a halted core
emits an idle record without changing its PC, registers or memory.

Example: the base-only single_core program reads 7 and 5 from initialized data
memory, adds them, writes 12 to M[32], and halts in 5 clocks. Initialization is
a testbench action, not an implicit processor instruction or hidden register.
