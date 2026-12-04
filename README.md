# Pinweave

One programmable execution engine drives eight board-to-board pins, waits for bounded input conditions, captures an input byte, and branches on a saved sample. A host can replace the 32-word volatile program while the engine is stopped. See [pinout and board bring-up](docs/info.md).

## Reproduce the evidence

- Run `python -m unittest -v` to check the reference engine and host framing.
- The [sequencer simulation](https://github.com/sharonbasovich/pinweave-rtl/actions/runs/47229324624/job/144691914186) compared 461 samples across thirteen cases against the reference.
- The [interface simulation](https://github.com/sharonbasovich/pinweave-rtl/actions/runs/47231111555/job/144698130389) tested loading, sample readback, refusal to overwrite a running program, and fault release using Icarus.
- [Physical verification](https://github.com/sharonbasovich/pinweave-rtl/actions/workflows/gds.yaml) uses the Tiny Tapeout CMOS5L toolchain. RTL simulation is not physical signoff or a silicon measurement.

The examples are UART transmit and I²C START, not full SPI or I²C controllers. This is a feasibility build, not a contest filing. Developed with OpenAI dot assistance.
