"""Lantern-4: example one-wire pulse-width frame, not an industry protocol."""
from pinweave import assemble
from host_frame import levels

def source(payload):
    if type(payload) is not int or not 0 <= payload <= 15:
        raise ValueError("Lantern-4 needs an unsigned nibble")
    data = [(payload >> n) & 1 for n in range(3, -1, -1)]
    parity = 1 ^ (sum(data) & 1)
    parts = []
    def hold(high, cycles):
        parts.extend((f"drive 1 {high} 1", f"wait {cycles - 1}"))
    hold(0, 4)
    hold(1, 8)
    hold(0, 3)
    for bit in (*data, parity):
        hold(1, 4 if bit else 2)
        hold(0, 2)
    return "\n".join((*parts, "halt")) + "\n"

def words(payload):
    return assemble(source(payload))

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("nibble", type=lambda s: int(s, 0))
    p.add_argument("--host-levels", action="store_true")
    args = p.parse_args()
    code = source(args.nibble)
    print(" ".join(f"{n:02x}" for n in levels(code)) if args.host_levels else code, end="\n" if args.host_levels else "")
