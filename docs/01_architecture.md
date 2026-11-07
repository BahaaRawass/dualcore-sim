# Architecture and design decisions

Authority: the five-page CCEE 324 project brief, especially the hints on pages
3-4 and the processor specifications on page 5. Python is explicitly permitted.
The brief's phrase "16-bit register" conflicts with its 8-bit register table.
This project follows the table: 8-bit data/registers and 16-bit instructions.
The statement "Core 0 PC != Core 1 PC" means distinct state objects; their
numeric values may coincide. No requirement is imposed that they always differ.

Single core: PC -> private instruction memory -> decoder -> control unit;
two register read ports -> ALU -> writeback multiplexer -> register write port.
LOAD also supplies the writeback multiplexer from data memory. STORE sends
register data to memory. The PC selects sequential, absolute jump, conditional
zero branch or hold on HALT. Each instruction completes in one model clock.

Each core owns its PC, register file, instruction memory, decoder, control unit
and ALU. Dual-core clocks evaluate both cores before committing state.
The final system has one shared 256 x 8 data memory. Reads observe the start of
the cycle. Writes commit at the end. For a same-address write conflict, Core 0
wins and Core 1's write is dropped (recorded in the trace); both PCs advance.
This is a deterministic educational two-port abstraction, not a model of a
single-port RAM with stalls. Software must avoid conflicting writes when both
values matter. Distinct-address writes both commit.

The PDF leaves addressing, memory timing, PC capacity and bonus instructions
unspecified. Those policies are design choices, not claims from the PDF.
LOAD/STORE use register [11:9], zero [8], immediate address [7:0].
The four bonus instructions are LI, ADDI, JMP and BEQZ. Opcode 1110 is reserved.
Programs contain 1..256 instructions; PCs count words, not bytes. Sequential
fall-through beyond loaded memory faults rather than implicitly halting.
