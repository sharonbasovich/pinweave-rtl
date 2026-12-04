# Pinweave architecture and verification

Pinweave is a small programmable sequencer for eight bidirectional pads. Its single execution engine reads 32 volatile 44-bit instruction words and holds one synchronized, masked input byte for branches. The host shifts instructions most-significant bit first and seals the loaded store on RUN. HALT holds the programmed pin states until CLEAR. Invalid operations, an out-of-range program counter and bounded-wait timeout stop the machine and release the outputs.

## Instruction encoding

The opcode is bits 43:40. Numbers below are decimal. Other fields are unused unless listed.

| Opcode | Instruction | Operands and behavior |
| --- | --- | --- |
| 1 | DRIVE | Mask [39:32], value [31:24], and output enable [23:16]. Only selected pads change. |
| 2 | WAIT | Nonzero cycle count [15:0]. |
| 3 | SAMPLE | Mask [39:32]. Retains one masked, synchronized input sample byte. |
| 4 | AWAIT | Mask [39:32], expected value [31:24], and nonzero timeout [15:0]. A match on the last cycle advances; timeout releases outputs. |
| 5 | JUMP_IF | Mask [39:32], expected value [31:24], absolute target [15:0]. Compares the retained sample. |
| 6 | HALT | Holds programmed outputs until CLEAR. |

The assembler validates masked comparisons and branch locations. The Python reference can replay longer programs; the physical store and host framer accept at most 32 words.

## Reproducible examples

From the project root, run `python spi_example.py 0xA5 --host-levels` to print the host load sequence. The SPI example emits one byte, checked at eight relevant rising clock edges. The `i2c_example.py` example covers address 0x52, ACK/NACK, brief stretching during the ACK clock and safe timeout. These are covered behaviors, not full peripheral compliance.

## Evidence

- Official [Tiny Tapeout build and precheck](https://github.com/sharonbasovich/pinweave-rtl/actions/runs/47251949869), commit `1dcd7ccd75f909b46dd87002df1a899e34da4465`: 10 accepted precheck cases and zero entries in the run's full SG13CMOS5L design-rule report for the top cell.
- [Post-route timing job](https://github.com/sharonbasovich/pinweave-rtl/actions/runs/47251949869/job/144801236293) for the same build: the archived resolved configuration sets the internal `clk` period to 100 ns (10 MHz). The nominal fast, slow and typical corner metrics each show zero setup, hold, maximum slew and maximum capacitance violations. The same archive records one maximum-fanout violation at each corner; this is not an all-metrics-clean claim. These are modeled internal checks at the configured period, not a maximum frequency, board I/O timing or silicon measurement.
- [Zero-delay functional replay](https://github.com/sharonbasovich/pinweave-rtl/actions/runs/47256955731/job/144786529620): SPI and I²C tests used a byte-identical copy of the passing build's gate netlist. This supports the covered functional traces and is separate from static timing and layout verification.

## AI assistance

The project used OpenAI/Codex assistance for implementation, examples, tests and this write-up. The reported checks come from executable runs and archived metrics, rather than an AI estimate of behavior. Reproduction remains limited to those precise cases, artifacts and tool versions.
