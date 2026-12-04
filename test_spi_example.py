import unittest

from host_frame import RUN, WRITE, levels
from pinweave import Core
from spi_example import source, spi_tx

def receiver(trace):
    """Independent SPI receiver: count edges at physical pins, not instructions."""
    previous = trace[0]
    rising, falling = [], []
    asserted, deasserted = [], []
    for cycle, status in enumerate(trace[1:], start=1):
        if (previous & 1) and not (status & 1):
            asserted.append(cycle)
        if not (previous & 1) and (status & 1):
            deasserted.append(cycle)
        if (previous ^ status) & 2:
            if (status | previous) & 1:
                raise AssertionError("clock edge outside active chip select")
            if status & 2:
                if (previous ^ status) & 4:
                    raise AssertionError("sample-edge setup time violated")
                rising.append((cycle, (status >> 2) & 1))
            else:
                falling.append(cycle)
        previous = status
    if len(asserted) != 1 or len(deasserted) != 1 or len(rising) != 8 or len(falling) != 8:
        raise AssertionError("frame boundaries or clock count incorrect")
    if asserted[0] + 1 != rising[0][0] or deasserted[0] != falling[-1] + 1:
        raise AssertionError("chip-select setup or hold violated")
    if [tick for tick, _ in rising] != list(range(rising[0][0], rising[0][0] + 16, 2)):
        raise AssertionError("unexpected SPI period")
    if [tick + 1 for tick, _ in rising] != falling:
        raise AssertionError("wrong pulse width")
    return int("".join(str(bit) for _, bit in rising), 2)

class SpiExampleTests(unittest.TestCase):
    def test_all_256_bytes_drive_an_exact_one_byte_frame(self):
        for value in range(256):
            with self.subTest(value=value):
                model, trace = Core(spi_tx(value)), []
                for _ in range(22):
                    model.step(0xFF)  # high input wires must not leak into output
                    trace.append(model.out)
                    self.assertEqual(model.oe, 7)  # never drive five other pins
                self.assertEqual(receiver(trace), value)
                self.assertTrue(model.halted)
                self.assertIsNone(model.err)
                self.assertEqual(trace[-1] & 3, 1)  # CS high, SCK low

    def test_host_packet_fits_actual_loader(self):
        program = spi_tx(165)
        frame = levels(source(165))
        self.assertEqual(len(program), 20)
        self.assertEqual(frame.count(WRITE), 20)
        self.assertEqual(frame[-2:], [RUN, 0])

    def test_receiver_rejects_captured_broken_trace(self):
        model, trace = Core(spi_tx(165)), []
        for _ in range(20):
            model.step(0)
            trace.append(model.out)
        trace[2] ^= 4  # MOSI changed on first rising edge
        with self.assertRaisesRegex(AssertionError, "setup"):
            receiver(trace)

    def test_refuses_values_outside_byte_range(self):
        for bad in (-1, 256, True, "0xff"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                spi_tx(bad)
