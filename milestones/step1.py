"""Inspect single-core datapath interfaces before introducing the ALU."""
from dualcore_sim.assembler import assemble
from dualcore_sim.control import ControlUnit
from dualcore_sim.decoder import Decoder
from dualcore_sim.instruction_memory import InstructionMemory
from dualcore_sim.pc import ProgramCounter
from dualcore_sim.registers import RegisterFile

pc, registers = ProgramCounter(), RegisterFile()
memory = InstructionMemory(assemble("ADD R1, R2, R3\nHALT"))
registers.write(2, 7)
registers.write(3, 5)
decoded = Decoder().decode(memory.fetch(pc.value))
print("PC -> instruction memory -> decoder:", decoded)
print("Decoder -> control unit:", ControlUnit().decode(decoded.opcode))
print("Register read ports A/B:", registers.read_pair(decoded.rs, decoded.rt))
print("ALU and writeback will be connected in milestone 2.")
