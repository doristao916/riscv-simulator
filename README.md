# RISC-V 32-bit Processor Simulator

A Python implementation of a 32-bit RISC-V processor simulator, featuring both a **single-stage** and a **5-stage pipelined** architecture. Built as a course project for NYU ECE-GY 6913 (Computing Systems Architecture) — passed all 10 autograder test cases.

---

## Features

### Single-Stage Core
- Fetch, decode, and execute in a single cycle
- Full instruction support: R-type, I-type, Load/Store, Branch, JAL, HALT

### 5-Stage Pipeline Core
- Classic **IF → ID → EX → MEM → WB** pipeline
- NOP propagation across all stages
- HALT detection with pipeline flush
- Per-cycle register file snapshot output

### Supported Instructions

| Type | Instructions |
|------|-------------|
| R-type | ADD, SUB, XOR, OR, AND |
| I-type | ADDI, XORI, ORI, ANDI |
| Memory | LW, SW |
| Branch | BEQ, BNE |
| Jump | JAL |
| System | HALT (0xFFFFFFFF) |

---

## How to Run

```bash
python main.py --iodir <path_to_input_directory>
```

Input directory needs:
- `imem.txt` — binary-encoded instructions (one byte per line)
- `dmem.txt` — binary-encoded data memory (one byte per line)

---

## Implementation Notes

- Big-endian binary decoding via bitwise operations
- Sign extension for I / S / B / J immediate formats
- Explicit state/nextState pipeline registers updated each cycle
- Register x0 hardwired to 0

---

## Course Context
- **Course**: ECE-GY 6913 Computing Systems Architecture  
- **Institution**: NYU Tandon School of Engineering  
- **Semester**: Fall 2024 | **Grade**: A
