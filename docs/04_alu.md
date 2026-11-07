# ALU design

The ALU is combinational: inputs A and B are unsigned 8-bit values, Control
selects one of eight operations, and Result is 8 bits. Zero is true exactly
when the masked Result equals zero. Zero is visible in traces but is not a
stored status register and is not consumed by BEQZ.

| Control | Operation | Result |
| --- | --- | --- |
| 0000 | ADD | (A + B) modulo 256 |
| 0001 | SUB | (A - B) modulo 256 |
| 0010 | AND | A & B |
| 0011 | OR | A OR B |
| 0100 | XOR | A XOR B |
| 0101 | NOR | 255 - (A OR B) |
| 0110 | SLL | (A shifted left by B) & 255 |
| 0111 | SRL | unsigned A shifted right by B |

ADDI reuses control 0000 and selects an immediate for B. Controls 8..15 are
not ALU operations, even when they are valid processor opcodes.
All eight operations are tested over every 256 x 256 input pair: 524,288
ALU evaluations against reference expressions, including their zero outputs.

Overflow and underflow wrap without exceptions: 255+1=0 and 0-1=255.
NOR masks Python's unbounded complement back to a byte. Shift B is used in
full; B=0 preserves A, and B>=8 gives 0 for both shifts. SRL zero-fills because
the input is unsigned. There is no arithmetic right shift, carry, borrow,
overflow flag, multiply, divide or signed comparison in this chosen ISA.
