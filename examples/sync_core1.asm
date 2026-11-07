; BONUS consumer: polling tolerates a producer with a longer instruction path.
wait: LOAD R1, 240
BEQZ R1, wait
LOAD R2, 32
ADDI R2, 1
STORE R2, 33
HALT
