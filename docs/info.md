## How it works

Pinweave runs a host-loaded sequence over eight general-purpose pins. It can drive with an enable mask, wait for a fixed number of clocks, wait for masked inputs up to a deadline, capture the latest sample, and branch on that sample. The volatile store holds 32 words. Reset and malformed instructions release the output enables; normal HALT retains programmed pin values until CLEAR.

## How to test

Hold each host UI level at least four complete core clocks. Start with CLEAR high and all other commands low, then lower CLEAR. Shift each 44-bit instruction most significant bit first. Set DATA before raising SHIFT; hold DATA while raising then lowering SHIFT. Pulse WRITE after exactly 44 bits. Repeat for each word, then pulse RUN. CLEAR aborts and unlocks. Host framing rejects partial words, empty runs, overflow and simultaneous command strobes. With READ_SAMPLE low, output bits from low to high are HALTED, LOCKED, two FAULT bits, BAD_LOAD and SAMPLE_SEEN. READ_SAMPLE high returns the last sampled byte. Use stable inputs; the two synchronization stages do not make simultaneous asynchronous bus transitions coherent.

Run `python -m unittest -v` for the Python model. With Icarus, run `iverilog -g2012 -Wall -s tb -o /tmp/tt-sim sequencer.v tt_um_sharonbasovich_pinweave.v tb_wrapper.v && vvp /tmp/tt-sim` for the interface bench.

UART transmit and I²C START examples are not full stacks. I²C uses external pull-ups. This is a work in progress; see the Actions results for verified physical evidence. Built with assistance from OpenAI dot.
