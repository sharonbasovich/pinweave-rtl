"""Model a 7-bit I²C write-address probe with open-drain SDA and SCL.

UIO0 is SDA; UIO1 is SCL. Both need external pull-ups. The data bits
run at a fixed rate; this example does not support stretching those
eight clocks, multi-master arbitration, or multiple data bytes.
ACK and STOP wait for sensed SCL before advancing. ACK is sampled once.
"""
from pinweave import assemble
from host_frame import levels

def source(address: int, timeout: int = 24) -> str:
    if type(address) is not int or not 0x08 <= address <= 0x77:
        raise ValueError("use an unreserved 7-bit address (0x08 through 0x77)")
    if type(timeout) is not int or not 4 <= timeout <= 65535:
        raise ValueError("allow 4 through 65535 cycles for bounded waits")
    # Every DRIVE value is zero. A line is high only if nobody pulls it low.
    program = [f"await 3 3 {timeout}", "drive 3 0 1"]  # idle, START
    program.append("drive 2 0 2")
    for bit in range(7, -1, -1):
        low_on_sda = 0 if ((address << 1) >> bit) & 1 else 1
        # Additional data updates share the falling SCL edge in this model.
        program.extend((f"drive 3 0 {2 | low_on_sda}", "drive 2 0 0"))
    # Ninth clock and STOP. Keep SDA low already when raising SCL for STOP
    # and release it only once the synchronized SCL-high condition is met.
    program.extend(("drive 2 0 2", "drive 1 0 0", "drive 2 0 0",
                    f"await 2 2 {timeout}", "sample 1",
                    "drive 3 0 3", "drive 2 0 0",
                    f"await 2 2 {timeout}", "drive 1 0 0", "halt"))
    return "\n".join(program) + "\n"

def build(address: int, timeout: int = 24):
    return assemble(source(address,timeout))
