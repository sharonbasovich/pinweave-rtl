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

The [wrapper regression](https://github.com/sharonbasovich/pinweave-rtl/actions/runs/47240101001/job/144729301116) executes both programs through the same host loader and checks the simulated pins. To replay the I²C case without GitHub Actions, run from the repository root with Icarus Verilog installed:

```sh
iverilog -g2012 -s tb_i2c -o /tmp/pinweave-i2c sequencer.v tt_um_sharonbasovich_pinweave.v tb_i2c_example.v
vvp /tmp/pinweave-i2c
```

UART TX is also exercised by the reference model and sequencer tests. These are protocol building blocks, not complete controllers. This is a feasibility build, not a contest filing. Developed with OpenAI dot assistance.

## Post-route functional replay

The [gate-level replay](https://github.com/sharonbasovich/pinweave-rtl/actions/runs/47256955731/job/144786529620) ran both original pin benches against the generated CMOS5L netlist from [layout run 47239265794](https://github.com/sharonbasovich/pinweave-rtl/actions/runs/47239265794). SPI emitted `A5` over eight rising clock edges; I²C demonstrated ACK/NACK, a three-cycle stretch, and safe timeout. The harness verifies the exact netlist, vectors, and pinned IHP models before replay. It maps the DUT ports by name and makes the library’s delayed inputs zero-delay aliases for Icarus. [Reproduction workflow](.github/workflows/gate-replay.yaml).

This is a **functional zero-delay** check, not timing signoff. The layout build reported zero final route, Magic DRC, LVS, and route antenna errors. Its separate official Tiny Tapeout precheck timed out; the [corrected physical run](https://github.com/sharonbasovich/pinweave-rtl/actions/runs/47251949869) is tracked independently. No precheck pass or silicon measurement is claimed here.
