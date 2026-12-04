# Pinweave

One programmable execution engine drives eight board-to-board pins, waits for bounded input conditions, captures an input byte, and branches on a saved sample. A host can replace the 32-word volatile program while the engine is stopped. See [pinout and board bring-up](docs/info.md).

## Reproduce the evidence

- Run `python -m unittest -v` to check the reference engine and host framing.
- The [sequencer simulation](https://github.com/sharonbasovich/pinweave-rtl/actions/runs/47229324624/job/144691914186) compared 461 samples across thirteen cases against the reference.
- The [interface simulation](https://github.com/sharonbasovich/pinweave-rtl/actions/runs/47231111555/job/144698130389) tested loading, sample readback, refusal to overwrite a running program, and fault release using Icarus.
- [Physical verification](https://github.com/sharonbasovich/pinweave-rtl/actions/workflows/gds.yaml) uses the Tiny Tapeout CMOS5L toolchain. RTL simulation is not physical signoff or a silicon measurement.

## Reprogram the same pins

| Program | What the simulator checks | Scope |
| --- | --- | --- |
| [SPI Mode 0 TX](spi_example.py) | `A5` on eight rising SCLK edges with chip select asserted | One transmit byte; no MISO |
| [I²C address probe](i2c_example.py) | Open-drain write address `0x52`, ACK/NACK readback, a three-cycle stretch on the ACK clock, and safe pin release if SCL stays low | External pull-ups; no stretching of the eight address clocks, arbitration, or data transfer |
| [Lantern-4](pulse_example.py) | The bench reloads two 27-word programs and decodes the UIO0 pulses as `A` and `5` with exact widths and odd parity | Original example protocol, transmit only; not a serial standard |

The [wrapper regression](https://github.com/sharonbasovich/pinweave-rtl/actions/runs/47240101001/job/144729301116) executes both programs through the same host loader and checks the simulated pins. To replay the I²C case without GitHub Actions, run from the repository root with Icarus Verilog installed:

```sh
iverilog -g2012 -s tb_i2c -o /tmp/pinweave-i2c sequencer.v tt_um_sharonbasovich_pinweave.v tb_i2c_example.v
vvp /tmp/pinweave-i2c
```

To replay Lantern-4 from the checkout (also with Icarus):

```sh
python -m unittest -v test_pulse_example
iverilog -g2012 -s tb_lantern -o /tmp/pinweave-lantern sequencer.v tt_um_sharonbasovich_pinweave.v tb_lantern.v
vvp /tmp/pinweave-lantern
```

The reference tests decode all 16 nibbles and reject invalid width and parity. The [RTL replay](https://github.com/sharonbasovich/pinweave-rtl/actions/runs/47432679643/job/145389747926) separately checks two loaded frames at the simulated output pins, a low idle state, and output release when the design is deselected.

UART TX is also exercised by the reference model and sequencer tests. These are protocol building blocks, not complete controllers. This is a feasibility build, not a contest filing. Developed with OpenAI dot assistance.

## Physical verification and post-route replay

- [Passing Tiny Tapeout CMOS5L GDS and official precheck](https://github.com/sharonbasovich/pinweave-rtl/actions/runs/47251949869), exact hardened source `1dcd7ccd75f909b46dd87002df1a899e34da4465`. Ten precheck cases succeeded; the full KLayout SG13CMOS5L report recorded zero violations for the design's top cell.
- [Functional gate-level replay](https://github.com/sharonbasovich/pinweave-rtl/actions/runs/47256955731/job/144786529620) executed the SPI and I²C benches. The gate netlist used by this replay is byte-identical to the one in the passing hardened packet. The same engine emitted SPI `A5` on eight rising clock edges, and reloaded I²C address `0x52` to exercise ACK/NACK, stretching on the ACK clock and safe timeout.
- The [Lantern-4 gate-level replay](https://github.com/sharonbasovich/pinweave-rtl/actions/runs/47437001085/job/145404618808) verified the same two frames against that exact passing netlist, without a new RTL or layout build.
- The replay uses zero-delay cell models. It does not establish complete SPI or I²C controller coverage, silicon performance, board operation, or contest acceptance.

The older official layout run's precheck timed out; the passing run above supersedes that result.

In that build, the archived resolved configuration sets the internal clock to 100 ns (10 MHz). The fast, slow and typical nominal corners each report zero setup, hold, max slew, and max capacitance violations, and one maximum-fanout violation. See the [exact timing job](https://github.com/sharonbasovich/pinweave-rtl/actions/runs/47251949869/job/144801236293). This shows modeled internal checks at that period, not a measured maximum frequency, board timing, or silicon behavior.

See the [architecture, instruction encoding, and reproducible verification](docs/architecture-and-verification.md) for the six opcodes and replay procedure.
