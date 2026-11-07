# Instruction formats

All instructions are 16-bit unsigned words; hex files use four hexadecimal
digits per line. Instructions have word addresses. All unused bits must be 0.

```text
R (ADD SUB AND OR XOR NOR SLL SRL)
 15       12 11     9 8      6 5      3 2      0
+-----------+--------+--------+--------+--------+
| opcode(4) | Rd (3) | Rs (3) | Rt (3) | 000    |
+-----------+--------+--------+--------+--------+

I (LOAD STORE LI ADDI BEQZ)
 15       12 11     9 8 7                       0
+-----------+--------+-+-------------------------+
| opcode(4) | reg(3) |0| immediate/address (8)   |
+-----------+--------+-+-------------------------+

J (JMP)
 15       12 11      8 7                        0
+-----------+---------+--------------------------+
| 1100      | 0000    | absolute target (8)      |
+-----------+---------+--------------------------+

H (HALT): 1111 0000 0000 0000 = 0xF000
```

LOAD and LI use the register field as Rd. STORE and BEQZ use it as Rs.
ADDI reads and writes the same register. This is an explicit format extension
for non-R instructions: the PDF does not specify how memory addresses fit.
An 8-bit immediate spans all 256 memory addresses without extra instructions.
The STORE source is in [11:9], not the R-format Rs position [8:6].

| Assembly | Calculation | Binary | Hex |
| --- | --- | --- | --- |
| ADD R1, R2, R3 | (0<<12) + (1<<9) + (2<<6) + (3<<3) | 0000 0010 1001 1000 | 0298 |
| LOAD R3, 0xA5 | (8<<12) + (3<<9) + 0xA5 | 1000 0110 1010 0101 | 86A5 |
| STORE R2, 0xF0 | (9<<12) + (2<<9) + 0xF0 | 1001 0100 1111 0000 | 94F0 |
| LI R7, 255 | (10<<12) + (7<<9) + 255 | 1010 1110 1111 1111 | AEFF |
| ADDI R1, 1 | (11<<12) + (1<<9) + 1 | 1011 0010 0000 0001 | B201 |
| JMP 42 | (12<<12) + 42 | 1100 0000 0010 1010 | C02A |
| BEQZ R2, 5 | (13<<12) + (2<<9) + 5 | 1101 0100 0000 0101 | D405 |
| HALT | 15<<12 | 1111 0000 0000 0000 | F000 |

The assembler accepts decimal, 0x hexadecimal, 0b binary, case-insensitive
mnemonics/registers, commas and ; or # comments. Labels are case-sensitive
absolute instruction indices and can appear before or after a branch. Only
JMP and BEQZ accept labels. Immediate operands are unsigned 0..255; to subtract
one using ADDI, encode 255. Errors include source line numbers.

Opcode E is illegal. Nonzero reserved bits are rejected rather than ignored.
Disassembly emits canonical numeric targets; reassembly preserves every word,
but comments and original label names are not recoverable from machine code.
