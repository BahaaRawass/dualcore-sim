"""Generate matching SVG/PNG diagrams using ReportLab's vector primitives."""

from pathlib import Path
import math

import pymupdf
from reportlab.graphics import renderPDF, renderSVG
from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib.colors import HexColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "diagrams"
INK, BLUE, PALE, TEAL = (HexColor(c) for c in ("#183047", "#235b85", "#edf4fa", "#117f78"))


def label(d, x, y, text, size=12, color=INK):
    d.add(String(x, y, text, fontName="Helvetica", fontSize=size, fillColor=color))


def box(d, x, y, width, height, title, subtitle=""):
    d.add(Rect(x, y, width, height, rx=7, fillColor=PALE, strokeColor=BLUE, strokeWidth=1.5))
    label(d, x + 12, y + height / 2 + (3 if subtitle else -4), title, 13)
    if subtitle:
        label(d, x + 12, y + height / 2 - 14, subtitle, 10)


def wire(d, points, text="", at=None, color=BLUE):
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        d.add(Line(x1, y1, x2, y2, strokeColor=color, strokeWidth=1.5))
    (x1, y1), (x2, y2) = points[-2:]
    angle = math.atan2(y2 - y1, x2 - x1)
    ends = [(x2 - 8 * math.cos(angle + delta), y2 - 8 * math.sin(angle + delta)) for delta in (-0.4, 0.4)]
    d.add(Polygon([x2, y2, *ends[0], *ends[1]], fillColor=color, strokeColor=color))
    if text and at:
        label(d, *at, text, 10, color)


def single_core():
    d = Drawing(1000, 600)
    label(d, 24, 570, "SINGLE-CORE DATAPATH", 22)
    label(d, 24, 546, "8-bit data / 16-bit instructions / one instruction per model clock", 12)
    box(d, 25, 405, 110, 62, "PC", "word index")
    box(d, 175, 405, 170, 62, "Instruction memory", "private / 1..256 words")
    box(d, 385, 405, 155, 62, "Decoder", "opcode + operands")
    box(d, 595, 405, 160, 62, "Control unit", "RegWrite, ALUOp, ...")
    wire(d, [(135, 436), (175, 436)])
    wire(d, [(345, 436), (385, 436)], "16b", (349, 450))
    wire(d, [(540, 436), (595, 436)], "opcode", (546, 450))
    box(d, 200, 260, 190, 65, "Register file", "8 x 8 / 2 read, 1 write")
    box(d, 480, 260, 145, 65, "ALU", "A, B -> result, zero")
    box(d, 700, 260, 180, 65, "Writeback MUX", "ALU / memory / imm")
    box(d, 700, 100, 180, 65, "Data memory port", "LOAD / STORE")
    box(d, 25, 100, 175, 65, "Next-PC select", "NEXT/JUMP/ZERO/HOLD")
    wire(d, [(445, 405), (445, 355), (295, 355), (295, 325)], "register indices", (305, 363))
    wire(d, [(390, 300), (480, 300)], "A / B (8b)", (399, 312))
    wire(d, [(625, 292), (700, 292)], "result", (638, 304))
    wire(d, [(675, 405), (675, 350), (550, 350), (550, 325)], "ALUOp / ALUSrc", (555, 360), TEAL)
    wire(d, [(755, 436), (920, 436), (920, 300), (880, 300)], "writeback select", (788, 449), TEAL)
    wire(d, [(790, 260), (790, 210), (300, 210), (300, 260)], "8-bit write data / RegWrite commits on edge", (370, 220))
    wire(d, [(840, 165), (840, 260)], "read data", (850, 197))
    wire(d, [(390, 275), (430, 275), (430, 130), (700, 130)], "STORE source (8b)", (460, 140))
    wire(d, [(465, 405), (465, 380), (155, 380), (155, 185), (100, 185), (100, 165)], "PC select bus*", (170, 387), TEAL)
    wire(d, [(520, 405), (520, 390), (960, 390), (960, 130), (880, 130)], "imm address (8b)", (765, 370))
    wire(d, [(80, 165), (80, 405)], "next PC", (27, 280))
    label(d, 25, 50, "Clock: evaluate from old state, then commit PC/registers/memory. HALT holds the PC.", 12)
    label(d, 25, 28, "*PC select bus summarizes decoded target, control, and the register-zero condition. Crossings are not joins.", 11)
    label(d, 25, 10, "For LI and ADDI, decoded immediate data feeds writeback and the ALU B selector (connections summarized).", 11)
    return d


def dual_core():
    d = Drawing(1000, 520)
    label(d, 25, 485, "DUAL-CORE SYSTEM", 22)
    label(d, 25, 460, "Private execution state; shared memory with deterministic end-of-cycle writes", 12)
    for x, core in [(70, 0), (560, 1)]:
        d.add(Rect(x, 270, 370, 145, rx=7, fillColor=PALE, strokeColor=BLUE, strokeWidth=1.5))
        label(d, x + 16, 393, f"CORE {core}", 15)
        label(d, x + 16, 367, "Private PC + instruction memory", 13)
        label(d, x + 16, 344, "Private decoder + control unit", 13)
        label(d, x + 16, 321, "Private register file R0-R7 + ALU", 13)
        label(d, x + 16, 290, "Own program; own HALT state", 11)
    box(d, 285, 145, 430, 70, "Memory arbitration", "Both reads see old state; Core 0 wins same-address writes")
    box(d, 340, 25, 320, 65, "Shared data memory", "256 addresses x 8 bits / reset = 0")
    wire(d, [(255, 270), (255, 180), (285, 180)], "address + write data", (82, 229))
    wire(d, [(745, 270), (745, 180), (715, 180)], "address + write data", (767, 229))
    wire(d, [(390, 215), (390, 270)], "read data", (400, 241))
    wire(d, [(610, 215), (610, 270)], "read data", (620, 241))
    wire(d, [(475, 145), (475, 90)], "writes", (422, 111))
    wire(d, [(550, 90), (550, 145)], "reads", (561, 111))
    return d


def instruction_formats():
    d = Drawing(1000, 390)
    label(d, 25, 350, "16-BIT INSTRUCTION FORMATS", 22)
    rows = [
        ("R / base ALU", [(4, "opcode", "15:12"), (3, "Rd", "11:9"), (3, "Rs", "8:6"), (3, "Rt", "5:3"), (3, "000", "2:0")]),
        ("I / memory, bonus", [(4, "opcode", "15:12"), (3, "reg", "11:9"), (1, "0", "8"), (8, "immediate / address / target", "7:0")]),
        ("J / JMP", [(4, "1100", "15:12"), (4, "0000", "11:8"), (8, "absolute target", "7:0")]),
        ("H / HALT", [(4, "1111", "15:12"), (12, "0000 0000 0000", "11:0")]),
    ]
    for row, (name, fields) in enumerate(rows):
        y = 260 - row * 70
        label(d, 25, y + 15, name, 13)
        x = 205
        for bits, text, indices in fields:
            width = bits * 46
            d.add(Rect(x, y, width, 40, strokeColor=BLUE, fillColor=PALE))
            label(d, x + 7, y + 15, text, 12)
            label(d, x + 7, y + 44, indices, 10)
            x += width
    label(d, 25, 15, "STORE source uses reg [11:9]. All unused bits must be zero. Opcode 1110 is reserved.", 12)
    return d


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, drawing in [("single_core", single_core()), ("dual_core", dual_core()), ("instruction_formats", instruction_formats())]:
        renderSVG.drawToFile(drawing, str(OUT / f"{name}.svg"))
        # Render in memory; SVG and PNG originate from the exact same drawing.
        document = pymupdf.open(stream=renderPDF.drawToString(drawing), filetype="pdf")
        document[0].get_pixmap(matrix=pymupdf.Matrix(1.6, 1.6)).save(str(OUT / f"{name}.png"))
        document.close()
        print(f"Wrote docs/diagrams/{name}.svg and .png")


if __name__ == "__main__":
    main()
