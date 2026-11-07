# Milestone completion record

All four milestones were implemented and tested in order before progressing.
The original stage-gate outputs from development were:

| Stage | Cumulative passing tests at gate | Demonstrated result |
| --- | --- | --- |
| 1 | 53 | Decoded ADD R1,R2,R3; controls and two read-port inputs 7 and 5 |
| 2 | 82 | All eight ALU operations; single core stored 12 at M[32] |
| 3 | 87 | Core 0 R3=12/PC=3; Core 1 R3=17/PC=5; separate registers |
| 4 | 97 | Flag handoff: result=12, ready=1, consumer result=13 |

The final full suite has 135 tests after adding example/CLI/trace integration and
strict opcode-type validation. Historical gate counts are therefore not the
current counts of each test module. The final authoritative stdout/JUnit evidence
is in results/pytest.txt and results/pytest.xml.

Stage source boundaries are preserved through separate hardware modules, four
tests/test_stepN.py files and four runnable milestone scripts. The first-stage
Git commit includes uv.lock and .python-version. The final checkout integrates
all four stages; it is not four separate copies of the simulator.
