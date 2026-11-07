# Design and Simulation of a Simplified Dual-Core Processor for Arithmetic and Logical Operations

CCEE 324 - Computer Organization | Fall 2026

Rafik Hariri University | Technical report | 7 November 2026

## Objective

This project combines the fundamental components of Computer Organization into a functioning, clock-based processor simulator. Two cores independently fetch, decode and execute instructions while communicating through shared data memory. Explicit hardware interfaces make the implementation suitable for a line-by-line live explanation.

The implementation follows all five pages of the supplied project brief, including the Projects Hints and Processor Specifications. Python is expressly permitted on page 2. All 11 base instructions retain their specified semantics, and four additional instructions enable immediate constants, loops and shared-memory synchronization.

| Property | Implemented specification |
| --- | --- |
| Cores | 2; each owns PC, registers, instruction memory, decoder, control unit and ALU |
| Data / registers | 8-bit unsigned; 8 writable registers R0-R7 per core |
| Instruction words | 16 bits; 1..256 words per private program memory |
| Data memory | Shared 256 x 8 bits; reset to zero |
| Clock | One instruction per active core per conceptual tick |
| ISA | 11 base instructions + BONUS LI, ADDI, JMP and BEQZ |
| Verification | 135 tests; 0 failures; 0 errors; 0 skipped |
| Demonstration | 14 checked scenarios; 83 total model clocks |

## Interpretation of the brief

The page-3 phrase "16-bit register" conflicts with the explicit page-5 specification. This design uses 8-bit registers/data and 16-bit instructions. The statement that the cores' PCs differ means independent state objects; their numeric values may coincide. Address encoding, PC capacity, memory arbitration and bonus formats are documented design choices where the PDF is silent.

The brief states that submission starts Wednesday, 25 November 2026 by midnight, with an in-person presentation on campus. The package includes a reproducible uv environment and a demonstration that works offline after initial synchronization.

## Report guide

The following sections cover single- and dual-core architecture, the ISA and formats, ALU, register file, control unit, shared memory, the four milestones, test evidence, trace excerpts, bonus features, limitations and presentation steps. The README maps every required deliverable to its file.

<!-- pagebreak -->

# Single-core architecture and implementation

![Single-core datapath](diagrams/single_core.png)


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

The decoder extracts fields and validates canonical bits. The control unit selects ALU operands, memory requests, writeback and next PC. Two register read ports feed the ALU; a single write port commits the selected result. The diagram summarizes immediate and PC-selection wiring for readability.

<!-- pagebreak -->

# Dual-core architecture and implementation

![Dual-core system](diagrams/dual_core.png)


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

<!-- pagebreak -->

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

<!-- pagebreak -->

# Instruction formats

All instructions are 16-bit unsigned words; hex files use four hexadecimal
digits per line. Instructions have word addresses. All unused bits must be 0.

![Instruction bit fields](diagrams/instruction_formats.png)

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

<!-- pagebreak -->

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

## Register-file design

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

<!-- pagebreak -->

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

## Worked decode

Word 0x0650 decodes as ADD R3, R1, R2. RegWrite=1, ALUOp=ADD, ALUSrc=REG and Writeback=ALU select the sum of old R1 and R2 for R3. MemRead=0 and MemWrite=0 leave memory unchanged. PCSelect=NEXT advances one instruction. With R1=7 and R2=5 the result is 12.

Decoder and control unit are separate objects in each core. The decoder assigns semantic Rd/Rs/Rt fields for each format. The core consumes the truth-table signals directly; the table is not merely explanatory documentation.

<!-- pagebreak -->

# Shared memory and clock arbitration

The final DualCoreSystem defaults to shared=True. Both cores refer to the same
SharedMemory object, holding 256 zero-initialized bytes at addresses 0..255.
For teaching milestone 3 only, shared=False creates two private data memories.
Instruction memories and all core components remain private in either mode.

Each tick is an evaluate/commit transaction:

1. Fetch and decode each active core's current instruction.
2. Read registers and memory from the old state; calculate pending results.
3. After both evaluations succeed, validate and arbitrate all memory writes.
4. Commit accepted writes and both cores' register/PC/HALT changes.
5. Record both cores under the same global cycle number.

| Simultaneous access | Defined behavior |
| --- | --- |
| Two reads, same or different address | Both receive start-of-cycle values |
| Read and write, same address | Read receives old value; write visible next tick |
| Two writes, different addresses | Both commit |
| Two writes, same address | Core 0 commits; Core 1 is dropped and traced |
| One halted core | It makes no requests; the active core continues |
| Decode/fetch fault during evaluation | Neither core nor memory commits that cycle |

This is a two-port behavioral abstraction. It does not claim a physical
single-port RAM can service both accesses in one hardware cycle. There are
no stalls, caches, coherence protocol, atomic read-modify-write instructions
or fairness guarantees for competing stores. Both PCs advance after a write
conflict; software should use separate output locations.

The bonus ready-flag example uses address 32 for the producer's result, 240
for ready, and 33 for the consumer's output. Core 0 writes 12 to address 32
before writing 1 to ready. Core 1 repeatedly LOADs ready and BEQZs back while
it is zero. After observing ready=1, it reads 12, adds 1, and writes 13.
The example is a single handoff after reset, not a reusable mailbox protocol.
Ordered one-instruction-per-cycle execution and next-tick visibility establish
the publication ordering; no unspecified host-thread scheduling is involved.

<!-- pagebreak -->

# Milestones and software organization

The simulator package follows the hardware diagram: pc.py, registers.py, instruction_memory.py, decoder.py, control.py, alu.py, memory.py, core.py and system.py. assembler.py handles text/machine-code conversion, while trace.py, scenarios.py and demo.py provide observable experiments. The simulator itself uses only the Python standard library.

| Milestone | Implemented and demonstrated | Tests passed at stage gate |
| --- | --- | --- |
| 1. Single-core datapath | State components, decoder, controls, assembler and bit fields | 53 |
| 2. ALU and single core | Eight operations, exhaustive operands, connected execution | 82 cumulative |
| 3. Independent cores | Private components, divergent PCs, separate register results | 87 cumulative |
| 4. Shared memory | Explicit arbitration, base handoff and ready-flag polling | 97 cumulative |

These are the actual cumulative counts before advancing to the next milestone. Later integration and validation tests expand the final suite. Each stage has its own test module and short runnable script. Separate modules and milestone folders preserve the staged presentation; reproducibility files are saved in the local Git repository.

## Clock algorithm

```text
1. Fetch/decode and evaluate both active cores using old state.
2. Validate all pending memory requests.
3. Commit accepted writes with Core 0 priority on conflicts.
4. Commit each core's register write, PC and HALT state.
5. Emit both trace records under the same global clock number.
```

Single-core tick uses the same evaluate/commit split with one memory port. Evaluation has no state changes, so a fault in either core cannot partially commit the current clock. Earlier successful cycles remain visible. All run paths enforce a maximum cycle count.

## Run each stage

```console
uv run python milestones/step1.py
uv run pytest tests/test_step1.py -q
uv run python milestones/step2.py
uv run pytest tests/test_step2.py -q
uv run python milestones/step3.py
uv run pytest tests/test_step3.py -q
uv run python milestones/step4.py
uv run pytest tests/test_step4.py -q
```

The uv project declares Python 3.10+ and pins the working interpreter series in .python-version. Runtime dependencies are empty; pytest and report/diagram libraries are development dependencies. uv.lock records the resolved versions. No alternative Python environment manager is needed.

<!-- pagebreak -->

# Test plan and verified results

The saved full-suite run reports **135 passing tests**, **0 failures**, **0 errors** and **0 skipped tests**. These counts come from results/pytest.xml. The tested interpreter was Python 3.13.15; compatibility is declared for Python 3.10+, but this saved run does not claim execution on every supported interpreter version.

| Area | Checks |
| --- | --- |
| PC / instruction memory | Independent counters, immutable programs, bounds, 256-word boundary, fetch faults |
| Register file | All registers, two reads, write enable, byte masking, non-aliasing |
| Decoder / assembler | All opcodes, worked hex encodings, labels, reserved bits, malformed operands, round trips |
| Control unit | Expected truth-table signals for every base and bonus opcode; invalid values/types |
| ALU | All 256 x 256 inputs per operation; result and zero output; named arithmetic/shift edge cases |
| Single core | LOAD/ALU/STORE/HALT, old-value reads, pure evaluation, branches and cycle limits |
| Dual core | Separate components, divergent PCs, early halt, isolation and fault atomicity |
| Shared memory | Same-cycle old reads, next-cycle visibility, both writer directions, conflicts and distinct writes |
| Demo / CLI | All 14 scenarios, saved trace fields, assembly/hex agreement, pause per clock, CLI errors |

The ALU suite performs **524,288 operand checks**. Reference shift results use multiplication or integer division by powers of two, independently of the implementation's explicit shift cases. Named tests expose ADD overflow, SUB underflow, zero shifts, shifts of eight or more, XOR/NOR truth cases and zero results.

## Saved evidence and reproduction

```console
uv sync --locked
uv run pytest -q
uv run python scripts/verify.py
```

The verification script invokes uv for the complete tests and demo, saves stdout and JUnit XML, and stops on nonzero exit. Evidence is in results/pytest.txt, results/pytest.xml, results/verification.json and results/demo_output.txt. Every demo prints PASS only after checking expected state and clock count.

The suite verifies this functional model, not gate delays, electrical correctness, synthesis or physical performance. Two conceptual cores do not imply host-thread parallelism or a measured speedup.

<!-- pagebreak -->

# Simulation results and trace schema

| Scenario | Clocks | Verified final result |
| --- | --- | --- |
| alu_add | 5 | ADD(170, 5) = 175 |
| alu_sub | 5 | SUB(170, 5) = 165 |
| alu_and | 5 | AND(170, 5) = 0 |
| alu_or | 5 | OR(170, 5) = 175 |
| alu_xor | 5 | XOR(170, 5) = 175 |
| alu_nor | 5 | NOR(170, 5) = 80 |
| alu_sll | 5 | SLL(170, 5) = 64 |
| alu_srl | 5 | SRL(170, 5) = 5 |
| single | 5 | Core 0 R3=12; M[32]=12 |
| independent | 5 | Core 0 R3=12, PC=3; Core 1 R3=17, PC=5; registers are separate |
| shared | 8 | Base-only handoff: M[32]=12 -> Core 1 computes M[33]=17 |
| bonus_loop | 10 | LI/ADDI/BEQZ/JMP countdown: R0=3 -> 2 -> 1 -> 0 |
| bonus_sync | 12 | Ready-flag handoff: M[32]=12, M[240]=1, M[33]=13 |
| conflict | 3 | Write conflict: Core 0 wins M[42]=11; Core 1 write of 22 is dropped |

The eight ALU fixtures initialize M[0]=170 and M[1]=5, then execute LOAD, LOAD, operation, STORE and HALT. Their complete traces are saved individually. The base-only single-core example initializes memory with 7 and 5. Initialization is an explicit testbench action, not an instruction or hidden hardware behavior.

## Trace interpretation

TXT files show PC before/after, word, disassembly, all registers, memory accesses and HALT each clock. Register and memory values are hexadecimal; PC/clock numbers are decimal. JSON adds semantic decoded fields, control signals, registers before/after, ALU operands/result/zero, branch decisions and store acceptance. Metadata records initial registers, initialized memory and all program words.

Dual-core clocks contain two rows, including an idle row for an already halted core. The 83 total clocks are the sum of separate scenarios, not one uninterrupted execution. Row counts differ from clock counts and from retired-instruction counts. The summary file and JSON metadata make this explicit.

<!-- pagebreak -->

# Trace excerpts from actual execution

Values in these tables are decimal. Rows are generated directly from the saved JSON traces.

## Single core: 7 + 5

| Clock | Core | PC | Instruction | Effect (decimal) |
| --- | --- | --- | --- | --- |
| 1 | 0 | 0 -> 1 | LOAD R1, 0 | read M[0]=7 |
| 2 | 0 | 1 -> 2 | LOAD R2, 1 | read M[1]=5 |
| 3 | 0 | 2 -> 3 | ADD R3, R1, R2 | R3=12 |
| 4 | 0 | 3 -> 4 | STORE R3, 32 | M[32]=12 OK |
| 5 | 0 | 4 -> 4 | HALT | HALT |

## Ready-flag communication

| Clock | Core | PC | Instruction | Effect (decimal) |
| --- | --- | --- | --- | --- |
| 4 | 0 | 3 -> 4 | STORE R3, 32 | M[32]=12 OK |
| 5 | 1 | 0 -> 1 | LOAD R1, 240 | read M[240]=0 |
| 6 | 0 | 5 -> 6 | STORE R4, 240 | M[240]=1 OK |
| 6 | 1 | 1 -> 0 | BEQZ R1, 0 | branch taken |
| 7 | 1 | 0 -> 1 | LOAD R1, 240 | read M[240]=1 |
| 8 | 1 | 1 -> 2 | BEQZ R1, 0 | not taken |
| 9 | 1 | 2 -> 3 | LOAD R2, 32 | read M[32]=12 |
| 10 | 1 | 3 -> 4 | ADDI R2, 1 | R2=13 |
| 11 | 1 | 4 -> 5 | STORE R2, 33 | M[33]=13 OK |

The consumer's clock-6 branch uses the zero loaded in clock 5. It observes ready=1 on its next LOAD in clock 7, exits the loop in clock 8, and reads the published result in clock 9. Core 0 wrote the data before the flag, so observing ready establishes that data are available.

## Same-address write arbitration

| Clock | Core | PC | Instruction | Effect (decimal) |
| --- | --- | --- | --- | --- |
| 2 | 0 | 1 -> 2 | STORE R1, 42 | M[42]=11 OK |
| 2 | 1 | 1 -> 2 | STORE R1, 42 | M[42]=22 DROPPED |

Both PCs advance, but only Core 0's value reaches memory. The rejected store is preserved in the trace.

<!-- pagebreak -->

# Bonus features, limitations and conclusions

## Bonus behavior

LI supplies constants without testbench initialization. ADDI reuses the ADD datapath with an unsigned immediate. JMP provides absolute control flow, while BEQZ reads a named register directly to decide a conditional branch. Their opcodes A-D occupy unused slots; opcode E remains reserved.

The countdown program combines all four: initialize R0=3, add 255 to subtract one modulo 256, branch to HALT at zero, otherwise jump backward. It completes in 10 clocks. The ready-flag scenario uses these capabilities with base LOAD/STORE for synchronization and completes in 12 clocks.

```text
LI R0, 3
loop: ADDI R0, 255
BEQZ R0, done
JMP loop
done: HALT
```

Other suggested extras such as MOV, NOT, SRA, SLT, NOP and two-register BEQ/BNE were not selected. The requested sensible subset is the four fully specified and tested instructions above; none of the 11 base instructions is repurposed.

## Limitations

The simulator models architectural behavior at explicit clock boundaries, not transistor/gate delays. It has no pipeline, cache, interrupts, stack or operating system. Data are unsigned bytes with modulo-256 arithmetic, without carry or signed-overflow flags. Program capacity is 256 instruction words per core.

Shared memory is a behavioral two-port abstraction, not a cycle-accurate physical RAM implementation. Same-address competing stores have fixed priority, with no retry or fairness. There are no atomic read-modify-write instructions. The ready flag represents a one-shot handoff after reset; repeated messages would require an acknowledgement/reset protocol.

The base-only communication example uses a fixed schedule delay. The bonus flag example removes that need by waiting on shared state. If the producer never sets ready, the cycle limit reports the runaway program rather than hanging indefinitely.

## Conclusion

The design demonstrates independent fetch/decode/execute paths, separate registers and PCs, correct eight-bit arithmetic/logical behavior, and deterministic shared-memory communication. Each milestone passed its stage tests before progression. Saved traces and test reports make the results reproducible, and the four bonus instructions extend the processor to loops and meaningful synchronization.

## Sources

Amal A. Arid, CCEE 324 Computer Organization - Project, Fall 2026, five-page assignment supplied as CCEE 324-Project Instructions.pdf. Pages 1-2 establish objectives, permitted implementations, milestones and deliverables; pages 3-4 contain hints and the base ISA; page 5 specifies processor dimensions and clock-based execution.

The user's request adds uv management, an assembler/disassembler, expanded tests, explicit addressing/arbitration, bonus features and report export. The component documents, ISA/control metadata and saved verification output are the implementation sources for this report. No external performance data are claimed.

<!-- pagebreak -->

# Live demonstration and talking points

Prepare on the presentation laptop before arriving on campus:

```console
uv sync --locked
uv run pytest -q
uv run python demo.py --quiet
```

Keep this entire project folder, including examples, pyproject.toml,
uv.lock and .python-version. First setup needs uv and internet access to fetch
the pinned interpreter/packages. After synchronization the standard-library
simulator can run with `uv run --offline python demo.py` without internet.
No GPU, HDL simulator, Graphviz executable or external service is needed.

The complete live demo is one command:

```console
uv run python demo.py --step
```

Enter executes one clock. Both core rows appear before the next pause. Ctrl+C
ends the presentation cleanly. Without --step, every clock prints automatically.
Register/memory data are hexadecimal; clock and PC values are decimal. Summary
sentences use decimal values. For example, R3=0C means decimal 12.

| Segment | What to say and point at | Expected result |
| --- | --- | --- |
| ALU fixtures | Eight control codes; inputs 170 and 5; NOR masked back to a byte | ADD 175, SUB 165, AND 0, OR/XOR 175, NOR 80, SLL 64, SRL 5 |
| Single core | Follow fetch, decode, register reads, ALU, writeback and PC | R3=12, M[32]=12 in 5 clocks |
| Independent cores | R1 is a different physical register in each core; PCs diverge | R3=12 versus 17; PCs 3 versus 5 |
| Base shared handoff | Core 0 stores in clock 4; Core 1 reads in clock 5 | M[32]=12, M[33]=17 |
| Bonus countdown | ADDI 255 subtracts one; BEQZ exits; JMP goes backward | R0 counts 3,2,1,0 |
| Bonus synchronization | Result first, ready flag second; consumer loops until ready | ready=1, result=12, consumer=13 |
| Conflict | Both stores request M[42]; show DROPPED beside Core 1 | Core 0's 11 remains |

For a shorter explanation, run one scenario at a time:

```console
uv run demo --scenario single --step
uv run demo --scenario independent --step
uv run demo --scenario shared --step
uv run demo --scenario bonus_sync --step
uv run demo --scenario conflict --step
uv run assemble examples/single_core.asm
uv run disassemble examples/single_core.hex
```

The complete presenter question-and-answer guide and source walkthrough are in docs/12_live_demo.md. Use that file during rehearsal; the README provides the full 12-deliverable submission checklist.
