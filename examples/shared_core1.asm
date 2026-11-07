; Base-only consumer: demonstration relies on this fixed clock schedule.
LOAD R1, 1
ADD R0, R0, R0 ; harmless delay using a BASE instruction, not a NOP opcode
ADD R0, R0, R0
ADD R0, R0, R0
LOAD R2, 32    ; cycle 5: producer's store committed at end of cycle 4
ADD R3, R2, R1
STORE R3, 33
HALT
