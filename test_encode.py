from pathlib import Path
import unittest
from encode import encode,vectors
from pinweave import assemble

class VectorTests(unittest.TestCase):
    def test_packed_wire_words(self):
        for text, bits in [
            ("drive 0x01 0x40 0x20",0x10140200000),
            ("wait 65535",0x2000000FFFF),
            ("sample 0xa5",0x3a500000000),
            ("await 0xff 0x55 3",0x4ff55000003),
            ("jump_if 0xf 0 1\nhalt",0x50f00000001),
            ("halt",0x60000000000)]:
            self.assertEqual(encode(assemble(text)[0]),bits)
    def test_replay_file_matches_generator_and_count(self):
        raw=Path("oracle.vec").read_text().splitlines()
        self.assertEqual(raw,list(vectors()))
        self.assertEqual(sum(r.startswith("CASE ") for r in raw),13)
        self.assertEqual(sum(int(r.split()[1]) for r in raw if r.startswith("STEPS ")),461)
        self.assertTrue(all(len(r.split())==8 for r in raw if r.count(" ")==7))
