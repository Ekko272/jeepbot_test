import struct
import unittest
from unittest.mock import patch
from jeepbot_drive import JeepBotDrive, MotorStatus, frame, parse_values


class FakeEndpoint:
    def __init__(self, fault_at=None):
        self.commands = []
        self.reads = 0
        self.fault_at = fault_at
    def set_duty(self, duty):
        self.commands.append(duty)
    def stop(self):
        self.commands.append('STOP')
    def get_status(self):
        self.reads += 1
        return MotorStatus(16, 1, .2, 0, 0, int(self.reads == self.fault_at), False, False)


class DriveTests(unittest.TestCase):
    def run_fake(self, drive, duty=.2, seconds=1):
        clock = [0.0]
        def sleep(dt):
            clock[0] += max(dt, .00001)
        with patch('jeepbot_drive.time.monotonic', side_effect=lambda: clock[0]), patch('jeepbot_drive.time.sleep', side_effect=sleep):
            drive.run(duty, seconds, confirmed_stationary=True)

    def test_fw_query_frame(self):
        self.assertEqual(frame(b'\x00'), bytes.fromhex('02 01 00 00 00 03'))

    def test_telemetry(self):
        p = bytearray(74); p[0] = 4; p[53] = 2; p[73] = 3
        for fmt, offset, val in [('>i',5,119),('>i',9,25),('>h',21,21),('>i',23,123),('>h',27,158)]:
            struct.pack_into(fmt,p,offset,val)
        s = parse_values(p)
        self.assertEqual((s.voltage,s.motor_current,s.input_current,s.duty,s.erpm,s.fault,s.timeout,s.kill_switch),(15.8,1.19,.25,.021,123,2,True,True))

    def test_ramp_and_stop(self):
        e = FakeEndpoint(); self.run_fake(JeepBotDrive(e))
        a = e.commands[:-1]
        self.assertEqual(e.commands[-1], 'STOP')
        self.assertAlmostEqual(max(a), .2)
        self.assertTrue(all(0 <= v <= .2 for v in a))
        self.assertTrue(all(y-x <= .01750001 for x,y in zip(a,a[1:])))

    def test_reverse_disabled(self):
        with self.assertRaises(ValueError): self.run_fake(JeepBotDrive(FakeEndpoint()), -.2)

    def test_reverse_enabled(self):
        e = FakeEndpoint(); self.run_fake(JeepBotDrive(e,allow_reverse=True), -.2)
        self.assertAlmostEqual(min(e.commands[:-1]), -.2)

    def test_fault_stops(self):
        e = FakeEndpoint(fault_at=3); d = JeepBotDrive(e)
        with self.assertRaises(RuntimeError): self.run_fake(d)
        self.assertEqual(e.commands[-1], 'STOP')
        with self.assertRaises(RuntimeError): self.run_fake(d)

    def test_invalid_limits(self):
        d = JeepBotDrive(FakeEndpoint())
        for duty, seconds in [(.21,1),(.2,6),(float('nan'),1),(.2,float('nan'))]:
            with self.assertRaises(ValueError): self.run_fake(d,duty,seconds)

    def test_confirmation(self):
        with self.assertRaises(ValueError): JeepBotDrive(FakeEndpoint()).forward()

    def test_brake_disabled(self):
        with self.assertRaises(NotImplementedError): JeepBotDrive(FakeEndpoint()).brake()


if __name__ == '__main__': unittest.main()
