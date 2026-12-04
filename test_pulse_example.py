from itertools import groupby
import unittest
from pinweave import Core
from encode import encode
from host_frame import CLEAR, WRITE, SHIFT, RUN, levels
from pulse_example import source, words

def receive(trace):
    runs = [(pin, sum(1 for _ in g)) for pin, g in groupby(trace)]
    if len(runs) != 13 or runs[:3] != [(0, 4), (1, 8), (0, 3)]:
        raise ValueError("framing")
    bits = []
    for i, pair in enumerate(zip(runs[3::2], runs[4::2])):
        (high, width), (low, gap) = pair
        if (high != 1 or low != 0 or width not in (2, 4)
            or (gap != 2 if i < 4 else gap < 2)):
            raise ValueError("symbol timing")
        bits.append(int(width == 4))
    if sum(bits) % 2 != 1:
        raise ValueError("odd parity")
    return sum(v << (3 - i) for i, v in enumerate(bits[:-1]))

def play(value):
    m = Core(words(value))
    trace = []
    for tick in range(65):
        m.step(0xFF if tick % 2 else 0)
        if m.oe != 1 or m.out & ~1:
            raise AssertionError("driven mask escapes UIO0")
        trace.append(m.out)
    if not m.halted or m.err or m.out:
        raise AssertionError("does not halt low")
    return trace

class LanternTests(unittest.TestCase):
    def test_all_frames_decode_through_pin_trace(self):
        for i in range(16):
            with self.subTest(i=i):
                self.assertEqual(receive(play(i)), i)
    def test_reconstruct_actual_words_from_shift_levels(self):
        for val in (0, 1, 10, 15):
            frame = levels(source(val))
            self.assertEqual(frame[:2], [CLEAR, 0])
            self.assertEqual(frame[-2:], [RUN, 0])
            words_from_bus, bits = [], []
            prev = 0
            for v in frame[2:-2]:
                if v & SHIFT and not prev & SHIFT:
                    bits.append(v & 1)
                if v & WRITE and not prev & WRITE:
                    self.assertEqual(len(bits), 44)
                    words_from_bus.append(int("".join(map(str, bits)), 2))
                    bits.clear()
                prev = v
            self.assertEqual(len(words_from_bus), 27)
            self.assertEqual(words_from_bus, [encode(i) for i in words(val)])
            self.assertFalse(bits)
    def test_independent_receiver_rejects_parity_corruption(self):
        trace = play(0)
        high_positions = [i for i,x in enumerate(trace) if x == 1 and (i == 0 or trace[i-1] == 0)]
        parity_rise = high_positions[-1]
        del trace[parity_rise:parity_rise+2]
        with self.assertRaisesRegex(ValueError, "parity"):
            receive(trace)
    def test_independent_receiver_rejects_bad_sync_and_invalid_width(self):
        trace = play(10)
        with self.assertRaisesRegex(ValueError, "framing"):
            receive(trace[1:])
        del trace[15]
        with self.assertRaisesRegex(ValueError, "timing"):
            receive(trace)
    def test_reject_invalid_input(self):
        for x in (-1,16,True,"A",None):
            with self.assertRaises(ValueError):
                words(x)
