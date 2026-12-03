import unittest
from pinweave import Core,assemble,uart_tx,i2c_start

class Pinweave(unittest.TestCase):
    def test_uart_all_bytes_against_independent_frame_definition(self):
        for value in range(256):
            c=Core(uart_tx(value,9))
            wave=[]
            for _ in range(90): c.step(0);wave.append(c.out&1)
            self.assertEqual(wave, [0]*9+sum(([int(x)]*9 for x in format(value,"08b")[::-1]),[])+[1]*9)
            c.step(0);self.assertTrue(c.halted)

    def test_i2c_never_drives_high_and_waits_for_released_bus(self):
        c=Core(i2c_start())
        for _ in range(7): c.step(0);self.assertEqual(c.oe,0)
        c.step(3);self.assertEqual(c.oe,0)
        c.step(3);self.assertEqual(c.oe,1)
        for _ in range(4):c.step(3);self.assertEqual(c.oe,1)
        c.step(3);self.assertEqual((c.oe,c.out),(3,0))
        c.step(3);self.assertTrue(c.halted)

    def test_deadline_arbitration_boundary_and_failsafe(self):
        for bound in (1,2,17):
            for match in range(1,bound+2):
                c=Core(assemble(f"drive 1 1 1\nawait 2 2 {bound}\nhalt"))
                c.step(0)
                for tick in range(1,bound+1): c.step(2 if tick==match else 0)
                if match>bound:self.assertEqual((c.halted,c.err,c.oe,c.out),(True,"timeout",0,0))
                else:self.assertIsNone(c.err)

    def test_sample_drives_conditional_jump_without_reading_live_pins(self):
        c=Core(assemble("sample 16\njump_if 16 16 3\nhalt\ndrive 4 4 4\nhalt"))
        for pins in (16,0,0,0):c.step(pins)
        self.assertEqual(c.capture,[(1,16)]);self.assertEqual((c.out,c.oe,c.halted),(4,4,True))

    def test_reset_clears_io_and_faults_mid_wait(self):
        c=Core(assemble("drive 4 4 4\nawait 1 1 2"))
        c.step(0);c.step(0)
        self.assertEqual(c.oe,4)
        c.reset()
        self.assertEqual((c.oe,c.out,c.tick,c.pc,c.remaining,c.err),(0,0,0,0,None,None))
        self.assertFalse(c.halted)

    def test_pc_fault_releases_driven_pins_without_a_halt_instruction(self):
        c=Core(assemble("drive 8 8 8"))
        c.step(0);self.assertEqual((c.out,c.oe),(8,8))
        c.step(0)
        self.assertEqual((c.err,c.out,c.oe),("pc",0,0))

    def test_validates_invalid_source_and_program_bounds(self):
        for text in ("", "wait 0", "drive 256 0 0", "await 4 1 12", "jump_if 1 1 4", "xyz"):
            with self.assertRaises(ValueError):assemble(text)
        core=Core(assemble("wait 1"))
        core.step(0);core.step(0)
        self.assertEqual((core.halted,core.err),(True,"pc"))

if __name__=="__main__":unittest.main()
