; Jump makes the PC path differ from Core 0's.
LI R1, 20
JMP work
LI R1, 99 ; skipped
work: LI R2, 3
SUB R3, R1, R2
HALT
