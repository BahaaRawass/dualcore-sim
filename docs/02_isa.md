# Instruction-set specification

Generated from `src/dualcore_sim/isa.py`.

| Opcode | Mnemonic / syntax | Format | Operation / behavior | Bonus |
| --- | --- | --- | --- | --- |
| 0000 | ADD Rd, Rs, Rt | R | Rd = (Rs + Rt) & 255 | Base |
| 0001 | SUB Rd, Rs, Rt | R | Rd = (Rs - Rt) & 255 | Base |
| 0010 | AND Rd, Rs, Rt | R | Rd = Rs & Rt | Base |
| 0011 | OR Rd, Rs, Rt | R | Rd = Rs &#124; Rt | Base |
| 0100 | XOR Rd, Rs, Rt | R | Rd = Rs ^ Rt | Base |
| 0101 | NOR Rd, Rs, Rt | R | Rd = ~(Rs &#124; Rt) & 255 | Base |
| 0110 | SLL Rd, Rs, Rt | R | Rd = (Rs << Rt) & 255; Rt >= 8 gives 0 | Base |
| 0111 | SRL Rd, Rs, Rt | R | Rd = Rs >> Rt; Rt >= 8 gives 0 | Base |
| 1000 | LOAD Rd, addr | I | Rd = Memory[addr] at cycle start | Base |
| 1001 | STORE Rs, addr | I | Memory[addr] = Rs if write wins arbitration | Base |
| 1010 | LI Rd, imm | I | Rd = imm | BONUS |
| 1011 | ADDI Rd, imm | I | Rd = (old Rd + imm) & 255 | BONUS |
| 1100 | JMP target | J | PC = absolute instruction index target | BONUS |
| 1101 | BEQZ Rs, target | I | PC = target if Rs == 0, else PC + 1 | BONUS |
| 1111 | HALT | H | Stop this core; keep PC on HALT | Base |

Opcode 1110 (E) is reserved and raises a clear error.

All registers/data are unsigned bytes. Arithmetic wraps modulo 256;
there are no overflow exceptions, carry flags or signed arithmetic.
Logical shifts use the full unsigned Rt value, without masking it to three bits.
Amounts 8..255 produce zero; a zero shift leaves the operand unchanged.
NOR is complemented and then masked to 8 bits.

LI and ADDI accept unsigned immediate bytes. JMP and BEQZ use absolute
instruction indices 0..255 (not byte offsets or relative displacements).
BEQZ directly compares its source register with zero; it does not depend
on a previous ALU flag. HALT stops only its own core and holds its PC.
