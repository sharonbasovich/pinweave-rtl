import unittest
from host_frame import levels, WRITE
from i2c_example import build, source
from pinweave import Core

def simulated(address, ack, *, busy_bus=False, stretch_ack=0):
    """Pull-ups and target; two sampled stages before the engine sees pins."""
    core = Core(build(address, timeout=12))
    last_wire, wire = (2 if busy_bus else 3), (2 if busy_bus else 3)
    sampled = wire
    clock_rises = stretched = 0
    edges, data = [], []
    for tick in range(120):
        core.step(sampled)
        if core.out & core.oe:
            raise AssertionError("an I²C output actively drove high")
        external_low = 1 if busy_bus else 0
        if clock_rises == 8:
            if ack:
                external_low |= 1
            if not (core.oe & 2) and stretched < stretch_ack:
                external_low |= 2
                stretched += 1
        if (core.pc in (22,23,24)) and ack and clock_rises == 9:
            external_low |= 1  # retain ACK through synchronized SAMPLE
        wire = (~(core.oe | external_low)) & 3
        sampled, last_at_input = last_wire, wire
        if last_wire & wire & 2 and (last_wire ^ wire) & 1:
            edges.append(("stop" if wire & 1 else "start", tick))
        if wire & 2 and not last_wire & 2:
            clock_rises += 1
            data.append(wire & 1)
        last_wire = last_at_input
        if core.halted:
            break
    return core, [x[0] for x in edges], data, wire

class I2cProbeTests(unittest.TestCase):
    def test_hosts_can_pack_all_unreserved_addresses(self):
        for address in range(0x08,0x78):
            self.assertLessEqual(len(build(address)),32)
            self.assertEqual(levels(source(address)).count(WRITE),len(build(address)))

    def test_receiver_observes_all_unreserved_address_bits_and_stop(self):
        for address in range(0x08,0x78):
            with self.subTest(address=address):
                core, boundaries, data, wire = simulated(address, False)
                self.assertEqual(boundaries,["start","stop"])
                self.assertEqual(data[:8],[int(x) for x in f"{address<<1:08b}"])
                self.assertEqual(len(data),10)  # 8 address bits, ACK clock, STOP clock
                self.assertFalse(core.oe)
                self.assertEqual(wire,3)
                self.assertEqual(core.last,1)
                self.assertIsNone(core.err)

    def test_device_ack_is_captured_after_three_cycle_clock_stretch(self):
        core, boundaries, bits, wire = simulated(0x52, True, stretch_ack=3)
        self.assertEqual(boundaries, ["start", "stop"])
        self.assertEqual(len(bits), 10)
        self.assertEqual(bits[8], 0)
        self.assertEqual(core.last, 0)
        self.assertEqual(wire, 3)
        self.assertIsNone(core.err)

    def test_permanent_ack_clock_stretch_times_out_without_false_stop(self):
        core, boundaries, bits, _ = simulated(0x52, True, stretch_ack=100)
        self.assertEqual(core.err, "timeout")
        self.assertEqual(core.capture, [])
        self.assertEqual(boundaries, ["start"])
        self.assertEqual(len(bits), 8)
        self.assertEqual(core.oe, 0)

    def test_busy_bus_timeout_releases_lines_before_start(self):
        core, boundaries, data, _=simulated(0x52,False,busy_bus=True)
        self.assertEqual(core.err,"timeout")
        self.assertEqual(boundaries,[])
        self.assertEqual(data,[])
        self.assertEqual(core.oe,0)

    def test_unreserved_address_and_timeout_validation(self):
        for bad in (-1,0x07,0x78,0x80,True):
            with self.assertRaises(ValueError):
                build(bad)
        with self.assertRaises(ValueError):
            build(0x52,timeout=3)
