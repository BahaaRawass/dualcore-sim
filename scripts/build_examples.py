"""Create the eight ALU fixtures and assemble every example to matching hex."""
from dualcore_sim.assembler import assemble
from dualcore_sim.scenarios import ALU_EXPECTED, EXAMPLES


def main():
    for op in ALU_EXPECTED:
        (EXAMPLES / f"alu_{op}.asm").write_text(
            f"; Base-only {op.upper()} fixture. Initial M[0]=170, M[1]=5.\n"
            f"LOAD R1, 0\nLOAD R2, 1\n{op.upper()} R3, R1, R2\nSTORE R3, 32\nHALT\n",
            encoding="utf-8")
    for source in sorted(EXAMPLES.glob("*.asm")):
        words = assemble(source.read_text(encoding="utf-8"))
        source.with_suffix(".hex").write_text("".join(f"{word:04X}\n" for word in words), encoding="utf-8")
        print(f"Assembled {source.name}: {len(words)} words")


if __name__ == "__main__":
    main()
