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
