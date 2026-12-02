"""Single-side JeepBot bench driver. No CAN or active braking in v1."""
from __future__ import annotations

import binascii
import math
import struct
import time
from dataclasses import dataclass
from typing import Protocol


def frame(payload: bytes) -> bytes:
    if not 1 <= len(payload) <= 255:
        raise ValueError('Only short VESC packets are supported')
    return bytes((2, len(payload))) + payload + struct.pack('>H', binascii.crc_hqx(payload, 0)) + b'\x03'


@dataclass(frozen=True)
class MotorStatus:
    voltage: float
    motor_current: float
    input_current: float
    duty: float
    erpm: int
    fault: int
    timeout: bool | None = None
    kill_switch: bool | None = None


def parse_values(p: bytes) -> MotorStatus:
    if len(p) < 54 or p[0] != 4:
        raise IOError('Unexpected VESC telemetry')
    status = p[73] if len(p) >= 74 else None
    return MotorStatus(
        voltage=struct.unpack_from('>h', p, 27)[0] / 10,
        motor_current=struct.unpack_from('>i', p, 5)[0] / 100,
        input_current=struct.unpack_from('>i', p, 9)[0] / 100,
        duty=struct.unpack_from('>h', p, 21)[0] / 1000,
        erpm=struct.unpack_from('>i', p, 23)[0],
        fault=p[53],
        timeout=None if status is None else bool(status & 1),
        kill_switch=None if status is None else bool(status & 2),
    )


class MotorEndpoint(Protocol):
    """Transport-independent interface; a future CAN endpoint can implement it."""
    def set_duty(self, duty: float) -> None: ...
    def get_status(self) -> MotorStatus: ...
    def stop(self) -> None: ...


class SerialVESC:
    COMM_GET_VALUES = 4
    COMM_SET_DUTY = 5
    COMM_SET_CURRENT = 6

    def __init__(self, port: str, baudrate: int = 115200):
        import serial
        self._serial = serial.Serial(port, baudrate, timeout=0.08, write_timeout=0.08)
        try:
            time.sleep(0.3)
            self._serial.reset_input_buffer()
        except BaseException:
            self._serial.close()
            raise

    def _send(self, payload: bytes) -> None:
        packet = frame(payload)
        if self._serial.write(packet) != len(packet):
            raise IOError('Incomplete serial write')

    def _receive(self) -> bytes:
        header = self._serial.read(2)
        if len(header) != 2 or header[0] != 2 or header[1] == 0:
            raise IOError('Missing or unexpected short-packet header')
        n = header[1]
        data = self._serial.read(n + 3)
        if len(data) != n + 3 or data[-1] != 3:
            raise IOError('Incomplete or invalid packet')
        p = data[:n]
        if binascii.crc_hqx(p, 0) != int.from_bytes(data[n:n+2], 'big'):
            raise IOError('CRC mismatch')
        return p

    def set_duty(self, duty: float) -> None:
        if not math.isfinite(duty) or abs(duty) > 0.20:
            raise ValueError('Bench duty must be within +/-0.20')
        self._send(struct.pack('>Bi', self.COMM_SET_DUTY, round(duty * 100000)))

    def get_status(self) -> MotorStatus:
        self._send(bytes((self.COMM_GET_VALUES,)))
        return parse_values(self._receive())

    def stop(self) -> None:
        # Request zero motor current, NOT active braking or wheel lock.
        self._send(struct.pack('>Bi', self.COMM_SET_CURRENT, 0))

    def close(self) -> None:
        if self._serial.is_open:
            try:
                self.stop()
            finally:
                self._serial.close()

    def __enter__(self) -> SerialVESC:
        return self

    def __exit__(self, *exc) -> None:
        self.close()


class JeepBotDrive:
    """Bounded, blocking drive commands for one side; no background heartbeat."""
    def __init__(self, endpoint: MotorEndpoint, *, max_duty: float = 0.20,
                 ramp_rate: float = 0.35, direction: int = 1,
                 allow_reverse: bool = False):
        if not math.isfinite(max_duty) or not 0 < max_duty <= 0.20:
            raise ValueError('max_duty must be in (0, 0.20]')
        if not math.isfinite(ramp_rate) or not 0 < ramp_rate <= 0.35:
            raise ValueError('ramp_rate must be in (0, 0.35] duty/second')
        if direction not in (-1, 1):
            raise ValueError('direction must be +1 or -1')
        self._endpoint = endpoint
        self.max_duty = max_duty
        self.ramp_rate = ramp_rate
        self.direction = direction
        self.allow_reverse = allow_reverse
        self._faulted = False

    def get_status(self) -> MotorStatus:
        return self._endpoint.get_status()

    def stop(self) -> None:
        self._endpoint.stop()

    def brake(self) -> None:
        raise NotImplementedError('Active braking is disabled on the lab power supply')

    @staticmethod
    def _check(s: MotorStatus) -> None:
        if s.fault or s.kill_switch is True:
            raise RuntimeError(f'VeSC not ready: fault={s.fault}, kill={s.kill_switch}')

    def forward(self, duty: float = 0.20, seconds: float = 1.0, *, confirmed_stationary: bool = False, on_status=None) -> None:
        if not math.isfinite(duty) or duty <= 0:
            raise ValueError('forward requires positive duty')
        self.run(duty, seconds, confirmed_stationary=confirmed_stationary, on_status=on_status)

    def reverse(self, duty: float = 0.20, seconds: float = 1.0, *, confirmed_stationary: bool = False, on_status=None) -> None:
        if not math.isfinite(duty) or duty <= 0:
            raise ValueError('reverse requires positive duty magnitude')
        self.run(-duty, seconds, confirmed_stationary=confirmed_stationary, on_status=on_status)

    def run(self, duty: float, seconds: float, *, confirmed_stationary: bool = False, on_status=None) -> None:
        """Ramp up then hold until total duration ends; finally request zero current.

        Operator must visually verify all connected wheels stationary before each run.
        ERPM is not reliable evidence of stationary brushed DC wheels.
        """
        if self._faulted:
            raise RuntimeError('Previous run failed; inspect hardware before restarting')
        if not math.isfinite(duty) or not 0 < abs(duty) <= self.max_duty:
            raise ValueError('Duty outside configured limit')
        if duty < 0 and not self.allow_reverse:
            raise ValueError('Reverse is disabled until independently validated')
        if not math.isfinite(seconds) or not 0 < seconds <= 5:
            raise ValueError('Bench runtime must be in (0, 5] seconds')
        if not confirmed_stationary:
            raise ValueError('Visually verify stationary wheels before running')
        try:
            self._check(self.get_status())
            start = time.monotonic()
            end = start + seconds
            last = start
            magnitude = 0.0
            while time.monotonic() < end:
                now = time.monotonic()
                # Cap dt so a host scheduling delay cannot cause a large jump.
                magnitude = min(abs(duty), magnitude + self.ramp_rate * min(now-last, 0.05))
                last = now
                command = math.copysign(magnitude, duty) * self.direction
                if time.monotonic() >= end:
                    break
                self._endpoint.set_duty(command)
                s = self.get_status()
                self._check(s)
                # Initial timeout is normal; if it persists after startup, abort.
                if now - start > 0.25 and s.timeout is True:
                    raise RuntimeError('Controller timeout while driving')
                if on_status is not None:
                    on_status(command, s)
                time.sleep(max(0.0, min(0.05, end-time.monotonic())))
        except BaseException:
            self._faulted = True
            raise
        finally:
            try:
                self.stop()
            except BaseException:
                self._faulted = True
                raise
