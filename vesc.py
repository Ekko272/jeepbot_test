
import serial
import struct
import binascii
import math


class VESC:

    COMM_SET_DUTY = 5
    COMM_SET_CURRENT = 6

    def __init__(self, port, baudrate=115200):
        self.serial = serial.Serial(
            port=port,
            baudrate=baudrate,
            timeout=0.1,
            write_timeout=0.1
        )

    def send_packet(self, payload):
        crc = binascii.crc_hqx(payload, 0)

        packet = (
            bytes([2, len(payload)])
            + payload
            + struct.pack(">H", crc)
            + bytes([3])
        )

        if self.serial.write(packet) != len(packet):
            raise IOError("Incomplete serial write")

    def set_duty(self, duty):
        if not math.isfinite(duty):
            raise ValueError("Invalid duty")

        # Initial bench-test limit: 2%
        if abs(duty) > 0.20:
            raise ValueError("Duty exceeds test limit")

        value = int(duty * 100000)

        payload = struct.pack(
            ">Bi",
            self.COMM_SET_DUTY,
            value
        )

        self.send_packet(payload)

    def stop(self):
        payload = struct.pack(
            ">Bi",
            self.COMM_SET_CURRENT,
            0
        )

        self.send_packet(payload)

    def close(self):
        try:
            self.stop()
        finally:
            self.serial.close()
