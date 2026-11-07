# Register-file design

Each core instantiates a different RegisterFile object holding 8 x 8 bits.
R0 is writable, just like R1-R7; there is no hardwired zero register.
Reset initializes all registers to zero. No mutable register list is exposed.

| Port | Width | Meaning |
| --- | --- | --- |
| Read address A / B | 3 bits each | Rs and Rt for R-format |
| Read data A / B | 8 bits each | Two combinational read values |
| Write address | 3 bits | Rd, or the common register for ADDI |
| Write data | 8 bits | ALU, LOAD or immediate result |
| Write enable | 1 bit | RegWrite from control unit |
| Clock | conceptual edge | Commit at the end of each simulator tick |

Both reads happen before the cycle's write. Thus ADD R1, R1, R1 uses the old
R1 twice, then writes the new R1 once. The simulator exposes write() for test
initialization; in execution only the core commit phase uses the write port.
Integers are masked with & 255 on enabled writes, including negative values.
Disabled writes preserve data. Invalid register indices are rejected even if
write enable is false. snapshot() returns an immutable tuple for traces/tests.

The independence test writes every register of one file and checks that the
other still holds zero. Integration tests also check object identity for the
PC, register file, decoder, control unit, ALU and instruction memory.
