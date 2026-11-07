; All four BONUS instructions: LI, ADDI, BEQZ, JMP.
LI R0, 3
loop: ADDI R0, 255 ; unsigned immediate 255 implements subtract-one modulo 256
BEQZ R0, done
JMP loop
done: HALT
