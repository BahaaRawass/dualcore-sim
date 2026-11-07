# Simulation results

The final recorded run passes 135 tests, with no failures, errors or skips.
The ALU tests include 524,288 operation/operand combinations. This is not a claim
of 524,288 separate pytest test cases: eight parameterized tests contain the
exhaustive loops. All 14 demo scenarios pass, totaling 83 conceptual clocks.

| Saved evidence | Contents |
| --- | --- |
| results/pytest.txt | Actual complete pytest stdout |
| results/pytest.xml | JUnit report with individual cases and timing |
| results/verification.json | Tested Python/platform, commands, test counts and demo summaries |
| results/demo_output.txt | Full unabridged cycle-by-cycle demo transcript |
| results/traces/summary.json | Checked final results and cycle counts |
| results/traces/*.txt | Readable per-scenario full traces |
| results/traces/*.json | Full fields and initial-state metadata |

JSON includes each core's cycle, PC before/after, word, disassembly, decoded
opcode/format/operands, control signals, registers before/after, register write,
ALU operands/result/zero, memory read, memory write request and acceptance,
branch decision and halt status. Idle halted cores have explicit empty fields.

All registers/memory are zero before testbench initialization. Each trace's
metadata records initialized memory, registers and program words. Plain-text
register/memory values are hexadecimal; PC/cycles are decimal. JSON numeric
values and result summaries are decimal except the four-digit machine words.

| Scenario | Clocks | Expected checked result |
| --- | --- | --- |
| alu_add | 5 | 170+5 = 175 |
| alu_sub | 5 | 170-5 = 165 |
| alu_and | 5 | 170 AND 5 = 0 |
| alu_or | 5 | 170 OR 5 = 175 |
| alu_xor | 5 | 170 XOR 5 = 175 |
| alu_nor | 5 | NOR(170,5) = 80 |
| alu_sll | 5 | 170 << 5 masked = 64 |
| alu_srl | 5 | 170 >> 5 = 5 |
| single | 5 | R3=12, M[32]=12 |
| independent | 5 | Core 0 R3=12, PC=3; Core 1 R3=17, PC=5 |
| shared | 8 | M[32]=12, M[33]=17 using only base instructions |
| bonus_loop | 10 | R0 counts 3 to 0 using all four bonus instructions |
| bonus_sync | 12 | M[32]=12, M[240]=1, M[33]=13 |
| conflict | 3 | Core 0's M[42]=11 wins; Core 1's 22 is dropped |

The base shared example uses a fixed schedule delay; bonus_sync uses a ready
flag. Dual-core traces contain two rows per global clock, including idle rows.
Thus row count is different from clock count and retired-instruction count.

Reproduce all evidence with `uv run python scripts/verify.py`. Runtime imports
only the standard library; the saved run used Python 3.13.15. The code declares
Python 3.10+ support, but no cross-version execution claim is made.
