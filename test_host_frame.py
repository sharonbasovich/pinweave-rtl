import unittest
from host_frame import CLEAR, RUN, WRITE, SHIFT, levels
from encode import encode
from pinweave import assemble

class BridgeEncodingTests(unittest.TestCase):
    def test_complete_program_roundtrip(self):
        src = "drive 129 1 129\nsample 90\njump_if 90 0 3\nhalt"
        frame = levels(src)
        self.assertEqual(frame[:2], [CLEAR, 0])
        self.assertEqual(frame[-2:], [RUN, 0])
        words, word, n = [], 0, 0
        for prev, level in zip(frame, frame[1:]):
            if level & SHIFT and not prev & SHIFT:
                self.assertEqual(prev & 1, level & 1)
                word, n = (word << 1) | (level & 1), n + 1
            if level & WRITE and not prev & WRITE:
                self.assertEqual(n, 44)
                words.append(word)
                word, n = 0, 0
        self.assertEqual(words, [encode(ins) for ins in assemble(src)])
    def test_exactly_32_accepted_but_33_refused(self):
        self.assertEqual(levels("halt\n" * 32).count(WRITE), 32)
        with self.assertRaisesRegex(ValueError, "32 words"):
            levels("halt\n" * 33)
    def test_bad_source_fails_before_any_trace(self):
        with self.assertRaises(ValueError):
            levels("jump_if 2 4 0")
