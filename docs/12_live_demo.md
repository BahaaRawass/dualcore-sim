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

| Segment               | What to say and point at                                         | Expected result                                            |
| --------------------- | ---------------------------------------------------------------- | ---------------------------------------------------------- |
| ALU fixtures          | Eight control codes; inputs 170 and 5; NOR masked back to a byte | ADD 175, SUB 165, AND 0, OR/XOR 175, NOR 80, SLL 64, SRL 5 |
| Single core           | Follow fetch, decode, register reads, ALU, writeback and PC      | R3=12, M[32]=12 in 5 clocks                                |
| Independent cores     | R1 is a different physical register in each core; PCs diverge    | R3=12 versus 17; PCs 3 versus 5                            |
| Base shared handoff   | Core 0 stores in clock 4; Core 1 reads in clock 5                | M[32]=12, M[33]=17                                         |
| Bonus countdown       | ADDI 255 subtracts one; BEQZ exits; JMP goes backward            | R0 counts 3,2,1,0                                          |
| Bonus synchronization | Result first, ready flag second; consumer loops until ready      | ready=1, result=12, consumer=13                            |
| Conflict              | Both stores request M[42]; show DROPPED beside Core 1            | Core 0's 11 remains                                        |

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

Suggested answers to likely questions:

- Why 8-bit registers? The explicit page-5 specification overrides the ambiguous
  page-3 phrase "16-bit register"; 16 bits describe the instruction.
- How does an address fit? Memory instructions use a separate I-format: opcode,
  3-bit register, reserved zero bit, 8-bit immediate address.
- What is simultaneous here? Both cores evaluate old state in one conceptual
  clock, then all changes commit. Host execution order cannot expose new stores
  early. This is a behavioral model, not a gate-delay or pipelined simulator.
- Why does a same-cycle load get the old value? That is our explicit memory
  timing policy. The next clock sees the committed value.
- Can both PCs be zero? Yes; they are separate state even when equal numerically.
- What happens on 255+1 or 0-1? Modulo-256 wrap gives 0 or 255, respectively.
- Is R0 special? No, all eight registers are writable.
- What if the producer never publishes? The consumer reaches the configured
  max-cycle limit with a clear error, rather than hanging the demo indefinitely.

Source walkthrough order: isa.py -> decoder.py -> control.py -> registers.py ->
alu.py -> core.evaluate -> memory.commit_writes -> core.commit -> system.tick ->
scenarios.py -> demo.py. The modules follow the block diagrams.
