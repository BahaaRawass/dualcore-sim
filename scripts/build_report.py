"""Compose the Markdown report from component docs and verified results; export PDF."""
from html import escape
import json
from pathlib import Path
import re

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Image, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT = ROOT / "output" / "pdf"
WIDTH = A4[0] - 92


def md_table(headers, rows):
    clean = lambda value: str(value).replace("|", "&#124;")
    return "\n".join(["| " + " | ".join(headers) + " |",
                      "| " + " | ".join("---" for _ in headers) + " |",
                      *("| " + " | ".join(clean(v) for v in row) + " |" for row in rows)])


def read_doc(name):
    return (DOCS / name).read_text(encoding="utf-8").strip()


def trace_table(name, selected):
    trace = json.loads((ROOT / "results" / "traces" / f"{name}.json").read_text())
    rows = []
    for r in trace["cycles"]:
        if (r["cycle"], r["core"]) not in selected:
            continue
        if r["memory_read"]:
            a, v = r["memory_read"]
            effect = f"read M[{a}]={v}"
        elif r["memory_write"]:
            w = r["memory_write"]
            effect = f"M[{w['address']}]={w['value']} " + ("OK" if w["committed"] else "DROPPED")
        elif r["register_write"]:
            reg, val = r["register_write"]
            effect = f"R{reg}={val}"
        elif r["halted"]:
            effect = "HALT"
        else:
            effect = "branch taken" if r["branch_taken"] else "not taken"
        rows.append([r["cycle"], r["core"], f"{r['pc_before']} -> {r['pc_after']}", r["instruction"], effect])
    return md_table(["Clock", "Core", "PC", "Instruction", "Effect (decimal)"], rows)


def make_markdown():
    v = json.loads((ROOT / "results" / "verification.json").read_text())
    tests = v["pytest"]
    sections = []
    sections.append(f"""# Design and Simulation of a Simplified Dual-Core Processor for Arithmetic and Logical Operations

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
| Verification | {tests['tests']} tests; {tests['failures']} failures; {tests['errors']} errors; {tests['skipped']} skipped |
| Demonstration | 14 checked scenarios; 83 total model clocks |

## Interpretation of the brief

The page-3 phrase "16-bit register" conflicts with the explicit page-5 specification. This design uses 8-bit registers/data and 16-bit instructions. The statement that the cores' PCs differ means independent state objects; their numeric values may coincide. Address encoding, PC capacity, memory arbitration and bonus formats are documented design choices where the PDF is silent.

The brief states that submission starts Wednesday, 25 November 2026 by midnight, with an in-person presentation on campus. The package includes a reproducible uv environment and a demonstration that works offline after initial synchronization.

## Report guide

The following sections cover single- and dual-core architecture, the ISA and formats, ALU, register file, control unit, shared memory, the four milestones, test evidence, trace excerpts, bonus features, limitations and presentation steps. The README maps every required deliverable to its file.
""")
    sections.append("# Single-core architecture and implementation\n\n"
                    "![Single-core datapath](diagrams/single_core.png)\n\n" +
                    read_doc("07_single_core.md").split("\n", 1)[1] + "\n\n"
                    "The decoder extracts fields and validates canonical bits. The control unit selects ALU operands, "
                    "memory requests, writeback and next PC. Two register read ports feed the ALU; a single write port "
                    "commits the selected result. The diagram summarizes immediate and PC-selection wiring for readability.")
    sections.append("# Dual-core architecture and implementation\n\n"
                    "![Dual-core system](diagrams/dual_core.png)\n\n" + read_doc("08_dual_core.md").split("\n", 1)[1])
    sections.append(read_doc("02_isa.md"))
    formats = read_doc("03_instruction_format.md")
    formats = re.sub(r"```text.*?```", "![Instruction bit fields](diagrams/instruction_formats.png)", formats, count=1, flags=re.S)
    sections.append(formats)
    sections.append(read_doc("04_alu.md") + "\n\n" + read_doc("05_register_file.md").replace("# Register-file design", "## Register-file design", 1))
    sections.append(read_doc("06_control_unit.md") + "\n\n## Worked decode\n\n"
                    "Word 0x0650 decodes as ADD R3, R1, R2. RegWrite=1, ALUOp=ADD, ALUSrc=REG and "
                    "Writeback=ALU select the sum of old R1 and R2 for R3. MemRead=0 and MemWrite=0 leave memory "
                    "unchanged. PCSelect=NEXT advances one instruction. With R1=7 and R2=5 the result is 12.\n\n"
                    "Decoder and control unit are separate objects in each core. The decoder assigns semantic Rd/Rs/Rt "
                    "fields for each format. The core consumes the truth-table signals directly; the table is not merely explanatory documentation.")
    sections.append(read_doc("09_shared_memory.md"))
    sections.append("""# Milestones and software organization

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
""")
    sections.append(f"""# Test plan and verified results

The saved full-suite run reports **{tests['tests']} passing tests**, **{tests['failures']} failures**, **{tests['errors']} errors** and **{tests['skipped']} skipped tests**. These counts come from results/pytest.xml. The tested interpreter was Python {v['python']}; compatibility is declared for Python 3.10+, but this saved run does not claim execution on every supported interpreter version.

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
""")
    summaries = md_table(["Scenario", "Clocks", "Verified final result"],
                         [[r["scenario"], r["cycles"], r["summary"]] for r in v["demo"]])
    sections.append("# Simulation results and trace schema\n\n" + summaries + "\n\n"
                    "The eight ALU fixtures initialize M[0]=170 and M[1]=5, then execute LOAD, LOAD, operation, STORE and HALT. "
                    "Their complete traces are saved individually. The base-only single-core example initializes memory with 7 and 5. "
                    "Initialization is an explicit testbench action, not an instruction or hidden hardware behavior.\n\n"
                    "## Trace interpretation\n\n"
                    "TXT files show PC before/after, word, disassembly, all registers, memory accesses and HALT each clock. "
                    "Register and memory values are hexadecimal; PC/clock numbers are decimal. JSON adds semantic decoded fields, "
                    "control signals, registers before/after, ALU operands/result/zero, branch decisions and store acceptance. "
                    "Metadata records initial registers, initialized memory and all program words.\n\n"
                    "Dual-core clocks contain two rows, including an idle row for an already halted core. The 83 total clocks "
                    "are the sum of separate scenarios, not one uninterrupted execution. Row counts differ from clock counts "
                    "and from retired-instruction counts. The summary file and JSON metadata make this explicit.")
    single = trace_table("single", {(i, 0) for i in range(1, 6)})
    sync = trace_table("bonus_sync", {(4, 0), (6, 0), (5, 1), (6, 1), (7, 1), (8, 1), (9, 1), (10, 1), (11, 1)})
    conflict = trace_table("conflict", {(2, 0), (2, 1)})
    sections.append("# Trace excerpts from actual execution\n\n"
                    "Values in these tables are decimal. Rows are generated directly from the saved JSON traces.\n\n"
                    "## Single core: 7 + 5\n\n" + single + "\n\n"
                    "## Ready-flag communication\n\n" + sync + "\n\n"
                    "The consumer's clock-6 branch uses the zero loaded in clock 5. It observes ready=1 on its next LOAD "
                    "in clock 7, exits the loop in clock 8, and reads the published result in clock 9. Core 0 wrote the "
                    "data before the flag, so observing ready establishes that data are available.\n\n"
                    "## Same-address write arbitration\n\n" + conflict + "\n\n"
                    "Both PCs advance, but only Core 0's value reaches memory. The rejected store is preserved in the trace.")
    sections.append("""# Bonus features, limitations and conclusions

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
""")
    live = read_doc("12_live_demo.md").split("Suggested answers to likely questions:")[0].strip()
    sections.append(live + "\n\nThe complete presenter question-and-answer guide and source walkthrough are in docs/12_live_demo.md. "
                    "Use that file during rehearsal; the README provides the full 12-deliverable submission checklist.")
    return "\n\n<!-- pagebreak -->\n\n".join(section.strip() for section in sections) + "\n"


def inline(text):
    text = escape(text.replace("&#124;", "|"))
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return re.sub(r"`([^`]+)`", r'<font name="Courier">\1</font>', text)


def render(markdown, output):
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Body", fontName="Helvetica", fontSize=9.2, leading=12.6, spaceAfter=8,
                              textColor=colors.HexColor("#213448")))
    styles.add(ParagraphStyle(name="TitleX", fontName="Helvetica-Bold", fontSize=18, leading=22, spaceAfter=14,
                              textColor=colors.HexColor("#173b5d")))
    styles.add(ParagraphStyle(name="SubX", fontName="Helvetica-Bold", fontSize=11.5, leading=14,
                              spaceBefore=7, spaceAfter=7, textColor=colors.HexColor("#117f78")))
    styles.add(ParagraphStyle(name="Cell", fontName="Helvetica", fontSize=7.8, leading=10,
                              textColor=colors.HexColor("#213448")))
    styles.add(ParagraphStyle(name="Head", parent=styles["Cell"], fontName="Helvetica-Bold", textColor=colors.white))
    styles.add(ParagraphStyle(name="CodeX", fontName="Courier", fontSize=7.5, leading=10,
                              backColor=colors.HexColor("#f0f5f8"), borderPadding=7, spaceAfter=10))
    story, lines, i = [], markdown.splitlines(), 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line == "<!-- pagebreak -->":
            story.append(PageBreak())
        elif line.startswith("# "):
            story.append(Paragraph(inline(line[2:]), styles["TitleX"]))
        elif line.startswith("## "):
            story.append(Paragraph(inline(line[3:]), styles["SubX"]))
        elif line.startswith("!["):
            match = re.fullmatch(r"!\[(.*?)\]\((.*?)\)", line)
            picture = Image(str(DOCS / match[2]))
            picture.drawHeight *= WIDTH / picture.drawWidth
            picture.drawWidth = WIDTH
            story.extend([picture, Spacer(1, 10)])
        elif line.startswith("```"):
            block = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                block.append(lines[i])
                i += 1
            story.append(Preformatted("\n".join(block), styles["CodeX"]))
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            i -= 1
            n = len(rows[0])
            if n == 10:
                # Abbreviate only the PDF header to keep the truth table readable.
                rows[0] = ["Op", "Name", "RegW", "MemR", "MemW", "ALUOp", "Src", "WB", "PC", "Halt"]
                widths = [42, 56, 45, 45, 45, 55, 50, 50, 70, WIDTH - 458]
            elif rows[0][0] == "Opcode":
                widths = [40, 110, 42, WIDTH - 235, 43]
            elif rows[0][0] == "Clock":
                widths = [34, 30, 50, 155, WIDTH - 269]
            elif n == 4:
                widths = [115, WIDTH - 290, 125, 50]
            elif n == 2:
                widths = [140, WIDTH - 140]
            elif rows[0][0] == "Scenario":
                widths = [90, 40, WIDTH - 130]
            elif n == 3:
                widths = [110, WIDTH - 225, 115]
            else:
                widths = [WIDTH / n] * n
            cells = [[Paragraph(inline(c), styles["Head" if index == 0 else "Cell"])
                      for c in row] for index, row in enumerate(rows)]
            t = Table(cells, colWidths=widths, repeatRows=1, hAlign="LEFT")
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#235b85")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#eff5f9"), colors.white]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]))
            story.extend([t, Spacer(1, 10)])
        else:
            paragraph = [line]
            while (i + 1 < len(lines) and lines[i + 1].strip()
                   and not lines[i + 1].startswith(("#", "|", "!", "```", "<!--", "- "))
                   and not re.match(r"\d+\. ", lines[i + 1])):
                i += 1
                paragraph.append(lines[i].strip())
            story.append(Paragraph(inline(" ".join(paragraph)), styles["Body"]))
        i += 1

    def decorate(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#117f78"))
        canvas.line(46, A4[1] - 33, A4[0] - 46, A4[1] - 33)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#516575"))
        canvas.drawString(46, A4[1] - 25, "CCEE 324  |  DUAL-CORE PROCESSOR")
        canvas.drawRightString(A4[0] - 46, A4[1] - 25, "FALL 2026")
        canvas.drawString(46, 25, "Design, implementation and verified simulation")
        canvas.drawRightString(A4[0] - 46, 25, f"Page {doc.page}")
        canvas.restoreState()

    document = SimpleDocTemplate(str(output), pagesize=A4, leftMargin=46, rightMargin=46,
                                 topMargin=50, bottomMargin=46, title="CCEE 324 - Dual-Core Processor Technical Report",
                                 author="CCEE 324 Project")
    document.build(story, onFirstPage=decorate, onLaterPages=decorate)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    markdown = make_markdown()
    (DOCS / "11_technical_report.md").write_text(markdown, encoding="utf-8")
    render(markdown, OUT / "technical_report.pdf")
    print("Wrote docs/11_technical_report.md and output/pdf/technical_report.pdf")


if __name__ == "__main__":
    main()
