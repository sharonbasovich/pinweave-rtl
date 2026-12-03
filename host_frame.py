"""Construct a byte trace for a host driving the Pinweave bridge's UI pins.

Each returned byte is a held level, not a clock cycle. Hold every level for at
least four complete core-clock periods. Use your own board clock generator.
"""
from encode import encode
from pinweave import assemble

CLEAR, RUN, WRITE, SHIFT = (1 << n for n in (4, 3, 2, 1))

def levels(source: str) -> list[int]:
    program = assemble(source)
    if len(program) > 32:
        raise ValueError("physical instruction RAM holds 32 words")
    result = [CLEAR, 0]
    for op in program:
        word = encode(op)
        for bit in range(43, -1, -1):
            data = (word >> bit) & 1
            result.extend([data, data | SHIFT, data])
        result.extend([WRITE, 0])
    return result + [RUN, 0]
