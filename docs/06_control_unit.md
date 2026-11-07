# Control-unit design

Generated from `src/dualcore_sim/control.py`.

| Opcode | Instruction | RegWrite | MemRead | MemWrite | ALUOp | ALUSrc | Writeback | PCSelect | HaltFlag |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0000 | ADD | 1 | 0 | 0 | ADD | REG | ALU | NEXT | 0 |
| 0001 | SUB | 1 | 0 | 0 | SUB | REG | ALU | NEXT | 0 |
| 0010 | AND | 1 | 0 | 0 | AND | REG | ALU | NEXT | 0 |
| 0011 | OR | 1 | 0 | 0 | OR | REG | ALU | NEXT | 0 |
| 0100 | XOR | 1 | 0 | 0 | XOR | REG | ALU | NEXT | 0 |
| 0101 | NOR | 1 | 0 | 0 | NOR | REG | ALU | NEXT | 0 |
| 0110 | SLL | 1 | 0 | 0 | SLL | REG | ALU | NEXT | 0 |
| 0111 | SRL | 1 | 0 | 0 | SRL | REG | ALU | NEXT | 0 |
| 1000 | LOAD | 1 | 1 | 0 | - | - | MEM | NEXT | 0 |
| 1001 | STORE | 0 | 0 | 1 | - | - | - | NEXT | 0 |
| 1010 | LI | 1 | 0 | 0 | - | - | IMM | NEXT | 0 |
| 1011 | ADDI | 1 | 0 | 0 | ADD | IMM | ALU | NEXT | 0 |
| 1100 | JMP | 0 | 0 | 0 | - | - | - | JUMP | 0 |
| 1101 | BEQZ | 0 | 0 | 0 | - | - | - | ZERO | 0 |
| 1111 | HALT | 0 | 0 | 0 | - | - | - | HOLD | 1 |

A dash means that the component is unused. NEXT selects PC+1, JUMP
selects the immediate target, ZERO selects the target only when Rs=0,
and HOLD leaves the PC unchanged. For memory instructions the immediate
directly drives the address port; no address addition is needed.

The core evaluates these signals to choose ALU operands, memory requests,
writeback and next PC. MemWrite is a request; arbitration determines whether
it commits. There are no stalls or pipeline stages in this model.
