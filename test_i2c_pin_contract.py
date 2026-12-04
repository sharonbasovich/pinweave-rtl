"""Check the pin bench target schedule against the executable core spec.

The Verilog bench is separate: this checks assertions have failing cases
before a simulator is available, not that RTL agrees with the core.
"""
from pathlib import Path
import unittest

from encode import encode
from i2c_example import build
from pinweave import Core, Op


def check(mode, program):
    core = Core(program)
    previous = meta = pads = 3
    pull_sda = pull_scl = target_active = False
    start = stop = rises = waited = 0
    address = 0
    ack = None
    for _ in range(85):
        core.step(pads)
        pads = meta
        if core.out & core.oe or core.oe & ~3:
            raise AssertionError("not open drain")
        wire = 3 & ~(core.oe | int(pull_sda) | (int(pull_scl) << 1))
        if previous & wire & 2 and (previous ^ wire) & 1:
            stop += bool(wire & 1)
            start += not (wire & 1)
        if wire & 2 and not previous & 2:
            rises += 1
            if rises <= 8:
                address = (address << 1) | (wire & 1)
            elif rises == 9:
                ack = wire & 1
        falling = previous & 2 and not wire & 2
        if mode and falling and rises == 8:
            pull_sda = pull_scl = target_active = True
        if target_active and pull_scl and not core.oe & 2:
            waited += 1
            if mode == 1 and waited == 3:
                pull_scl = False
        if target_active and falling and rises == 9:
            pull_sda = target_active = False
        meta = 3 & ~(core.oe | int(pull_sda) | (int(pull_scl) << 1))
        previous = wire
    if address != 0xA4 or (start, core.oe) != (1, 0) or not core.halted:
        raise AssertionError("address/start/release")
    if mode == 2:
        if (stop, rises, core.err, core.capture) != (0, 8, "timeout", []) or waited < 24:
            raise AssertionError("timeout was not safe")
    elif (stop, rises, ack, core.last, core.err, previous) != (
        1, 10, int(mode == 0), int(mode == 0), None, 3
    ) or (mode == 1 and waited != 3):
        raise AssertionError("bad waveform or synchronized readback")


class PinContractTests(unittest.TestCase):
    def test_fixture_matches_encoder_and_all_cases(self):
        program = build(0x52)
        self.assertEqual([int(line, 16) for line in Path("i2c-52.words").read_text().splitlines()],
                         [encode(op) for op in program])
        for mode in range(3):
            with self.subTest(mode=mode):
                check(mode, program)

    def test_address_or_pin_polarity_corruption_is_detected(self):
        with self.assertRaisesRegex(AssertionError, "address"):
            check(0, build(0x53))
        program = list(build(0x52))
        program[1] = Op("drive", 3, 1, 1)
        with self.assertRaisesRegex(AssertionError, "open drain"):
            check(0, program)

    def test_no_sample_or_missing_wait_is_detected(self):
        program = list(build(0x52))
        program[23] = Op("wait", 1)
        with self.assertRaisesRegex(AssertionError, "readback"):
            check(0, program)
        program = list(build(0x52))
        program[22] = Op("wait", 1)
        with self.assertRaises(AssertionError):
            check(2, program)
