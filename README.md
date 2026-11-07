# CCEE 324 - Simplified Dual-Core Processor

A complete Python simulation of two independent 8-bit cores with 16-bit
instructions and shared 256-byte memory. Built for Computer Organization,
Fall 2026, Rafik Hariri University. The simulator uses only the standard library.

**Verified:** 135 tests pass, including 524,288 ALU operand checks. All 14 demo
scenarios pass across 83 model clocks. Full outputs are saved under `results/`.

A portable copy is in [output/dualcore_project.zip](output/dualcore_project.zip).
Extract it, open the included project folder, and follow setup below. The ZIP
contains source, examples, tests and all deliverables; it omits local environments,
caches and Git internals.

## Setup and run

Install uv if it is not already available, then open a terminal in this project
folder. First synchronization needs internet access. uv uses `.python-version`
(3.13) and `uv.lock` to reproduce the tested environment. The code supports
Python 3.10+; the saved test run used Python 3.13.15.

```console
uv sync --locked
uv run python demo.py
uv run python demo.py --step
uv run pytest -q
```

The first demo command runs the entire presentation automatically. `--step`
pauses **before each clock**, shows both core rows together, and waits for Enter.
Ctrl+C stops cleanly. Register and memory values are hexadecimal; PC and cycle
numbers are decimal. Printed summary values are decimal.

```console
uv run demo --quiet
uv run demo --scenario independent --step
uv run demo --scenario shared --step
uv run demo --scenario bonus_sync --step
uv run demo --scenario conflict --step
uv run demo --max-cycles 1000 --save results/traces
uv run --offline python demo.py --quiet
```

Offline execution works after the environment has been synchronized. Keep the
complete repository, including `examples/`; the editable package loads those
assembly files. No GPU, HDL tools, Graphviz installation or external service is
required. The installed `demo`, `assemble` and `disassemble` entry points are
intended for this project checkout.

## All 12 deliverables

| # | Deliverable | File or folder | Status |
| --- | --- | --- | --- |
| 1 | Single-core and dual-core architecture diagrams | [docs/diagrams/](docs/diagrams/) (PNG + SVG); [design decisions](docs/01_architecture.md) | Complete |
| 2 | Instruction-set specification | [docs/02_isa.md](docs/02_isa.md) | Complete |
| 3 | Instruction formats and worked hex examples | [docs/03_instruction_format.md](docs/03_instruction_format.md); [bit-field diagram](docs/diagrams/instruction_formats.svg) | Complete |
| 4 | ALU design | [docs/04_alu.md](docs/04_alu.md); [alu.py](src/dualcore_sim/alu.py) | Complete |
| 5 | Register-file design | [docs/05_register_file.md](docs/05_register_file.md); [registers.py](src/dualcore_sim/registers.py) | Complete |
| 6 | Control-unit truth table | [docs/06_control_unit.md](docs/06_control_unit.md); [control.py](src/dualcore_sim/control.py) | Complete |
| 7 | Single-core implementation | [core.py](src/dualcore_sim/core.py); [component explanation](docs/07_single_core.md) | Complete |
| 8 | Dual-core implementation | [system.py](src/dualcore_sim/system.py); [component explanation](docs/08_dual_core.md) | Complete |
| 9 | Shared-memory implementation and arbitration | [memory.py](src/dualcore_sim/memory.py); [memory policy](docs/09_shared_memory.md) | Complete |
| 10 | Simulation results and pytest report | [results/](results/); [trace guide](docs/10_simulation_results.md); [pytest output](results/pytest.txt) | Complete |
| 11 | Final technical report | [Markdown](docs/11_technical_report.md); [PDF](output/pdf/technical_report.pdf) | Complete |
| 12 | Live demonstration and presenter notes | [demo.py](demo.py); [talking points](docs/12_live_demo.md) | Complete |

## Four tested milestones

The milestone modules/folders are the staged deliverables; the source package is
their final integrated version. Each stage was tested before starting the next.
See [milestone record](milestones/README.md) for the original stage-gate counts.

| Step | Scope | Demo | Dedicated tests |
| --- | --- | --- | --- |
| 1 | Design the single-core datapath | `uv run python milestones/step1.py` | `uv run pytest tests/test_step1.py -q` |
| 2 | ALU and connected single core | `uv run python milestones/step2.py` | `uv run pytest tests/test_step2.py -q` |
| 3 | Independent dual-core execution | `uv run python milestones/step3.py` | `uv run pytest tests/test_step3.py -q` |
| 4 | Shared memory and flag handoff | `uv run python milestones/step4.py` | `uv run pytest tests/test_step4.py -q` |

## Architecture and explicit design decisions

Each core owns a PC, eight writable 8-bit registers, instruction memory, decoder,
control unit and ALU. Core 0 R1 and Core 1 R1 are different physical state.
PCs can have equal numeric values while remaining independent objects.

The source PDF's page-3 phrase "16-bit register" conflicts with its page-5 table.
This project follows the table: **8-bit data/registers, 16-bit instructions**.
The PDF does not specify LOAD/STORE addressing. This project adopts the requested
immediate form: opcode `[15:12]`, register `[11:9]`, zero `[8]`, address `[7:0]`.
For STORE, the register field names the source. Base ALU instructions retain the
PDF's `[opcode:4][Rd:3][Rs:3][Rt:3][unused:3]` format unchanged.

Both cores evaluate old state before either commits. Loads see start-of-cycle
memory. Stores are visible next clock. Different-address stores both commit;
same-address stores give **Core 0 priority**, drop Core 1's request, and trace it
as `DROPPED`. Both PCs still advance. This is an educational two-port abstraction
with no stalls, cache or fairness guarantee. The default system shares memory;
only the independent milestone selects `shared=False` for isolation.

Unsigned arithmetic wraps modulo 256. NOR is masked to a byte. Shift amounts use
all eight bits of the source register: 0 leaves the operand unchanged; >=8 gives
zero. HALT holds that core's PC. Programs have 1..256 instructions; falling off
the loaded program faults instead of silently stopping or wrapping.

## Base ISA and BONUS subset

Base opcodes: `0 ADD`, `1 SUB`, `2 AND`, `3 OR`, `4 XOR`, `5 NOR`, `6 SLL`,
`7 SRL`, `8 LOAD`, `9 STORE`, `F HALT`.

| BONUS opcode | Instruction | Meaning |
| --- | --- | --- |
| A / 1010 | `LI Rd, imm` | Load unsigned immediate byte |
| B / 1011 | `ADDI Rd, imm` | Add immediate to old Rd, wrapping modulo 256 |
| C / 1100 | `JMP target` | Absolute instruction-index jump |
| D / 1101 | `BEQZ Rs, target` | Branch if the source register is zero |

Opcode E remains reserved. The requested sensible subset is these four bonus
instructions. They are fully tested and demonstrated in `bonus_loop` and
`bonus_sync`. The synchronization example publishes result 12 at M[32], then sets
ready M[240]=1; the consumer waits, loads the result and writes 13 at M[33].

## Assembler, disassembler and example programs

```console
uv run assemble examples/single_core.asm
uv run assemble examples/single_core.asm -o examples/single_core.hex
uv run disassemble examples/single_core.hex
uv run python scripts/build_examples.py
```

The assembler supports decimal, `0x` hex, `0b` binary, commas, `;`/`#` comments,
case-insensitive mnemonics/registers and case-sensitive labels. Only branches
accept label operands. Hex files contain one four-digit instruction word per
line. The decoder rejects reserved bits and opcode E. Errors explain invalid
registers, addresses, operands, labels and runaway execution.

Examples include eight base-only ALU fixtures, a base-only single core, separate
independent core programs, base shared handoff, bonus flag synchronization,
countdown and competing writes. Assembly is the demo source; the tests verify
every accompanying `.hex` file matches it. The base examples explicitly preload
data memory in their testbench. Their initial state is saved in trace metadata.

## Rebuild saved evidence and documents

```console
uv run python scripts/build_examples.py
uv run python scripts/build_tables.py
uv run python scripts/build_diagrams.py
uv run python scripts/verify.py
uv run python scripts/build_report.py
uv run python scripts/check_report.py
uv run python scripts/package_project.py
```

`verify.py` runs the full tests and full demo, captures stdout and writes JUnit
XML plus full JSON/TXT traces. `build_tables.py` derives the ISA/control documents
from execution metadata. The PDF and Markdown report use those component docs
and saved results. `check_report.py` renders each PDF page for visual review and
checks page bounds/text. After changing content, inspect those rendered pages.

## Project structure

```text
src/dualcore_sim/     Hardware components, assembler, traces, scenarios and CLI
tests/               Component, milestone and end-to-end tests
milestones/          Four short stage demonstrations and progression record
examples/            18 assembly programs and matching machine-code hex files
docs/                Numbered design deliverables, report and presenter notes
docs/diagrams/       Single/dual-core and encoding diagrams in PNG and SVG
results/             Test reports, demo transcript and reproducible traces
output/pdf/          Final technical report PDF
scripts/             Rebuild diagrams, documents, examples and verification
demo.py              Main presentation entry point
pyproject.toml       uv project, scripts and development dependencies
uv.lock              Reproducible resolved environment
.python-version      Interpreter series used for the project
```

The original five-page assignment PDF is preserved in the project root.
The assignment states submission begins Wednesday, November 25, 2026 by midnight,
with an in-person presentation. Rehearse with [the presenter notes](docs/12_live_demo.md).
