"""Transmit a single SPI mode-0 byte over host-loaded Pinweave instructions.

UIO pin 0: active-low CS; pin 1: SCK; pin 2: MOSI. MISO is not read.
One core cycle per SCK half period; select the external core clock to fit
the receiver's setup, hold, and clock-period requirements.
"""
from pinweave import assemble
from host_frame import levels

CS, SCK, MOSI = 1, 2, 4
PINS = CS | SCK | MOSI

def source(byte: int) -> str:
    if type(byte) is not int or not 0 <= byte <= 255:
        raise ValueError("SPI transmit requires one unsigned byte")
    program = [f"drive {PINS} {CS} {PINS}"]
    for bit in range(7, -1, -1):
        data = MOSI if byte & (1 << bit) else 0
        program.extend((f"drive {PINS} {data} {PINS}", f"drive {SCK} {SCK} {SCK}"))
    program.extend((f"drive {SCK} 0 {SCK}", f"drive {CS} {CS} {CS}", "halt"))
    return "\n".join(program) + "\n"

def spi_tx(byte: int):
    return assemble(source(byte))

if __name__ == "__main__":
    import argparse
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("byte", type=lambda x: int(x, 0))
    cmd.add_argument("--host-levels", action="store_true")
    args = cmd.parse_args()
    code = source(args.byte)
    print((" ".join(f"{x:02x}" for x in levels(code))+"\n") if args.host_levels else code, end="")
