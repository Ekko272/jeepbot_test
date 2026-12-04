import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from jeepbot_drive import SerialVESC

PORT1 = "/dev/cu.usbmodem4"
PORT2 = "/dev/cu.usbmodem3041"

DUTY = 0.15
DURATION = 10
RAMP_RATE = 0.35

with SerialVESC(PORT1) as vesc1, SerialVESC(PORT2) as vesc2:

    try:
        for vesc in (vesc1, vesc2):
            status = vesc.get_status()
            print(status)

            if status.fault != 0 or status.kill_switch is not False:
                raise RuntimeError("VESC is not ready")

        if input("Confirm safe bench setup (type YES): ") != "YES":
            raise RuntimeError("Test cancelled")

        print("Starting both motors...")

        start = time.monotonic()

        while time.monotonic() - start < DURATION:

            for vesc in (vesc1, vesc2):
                status = vesc.get_status()

                if status.fault or status.kill_switch is not False:
                    raise RuntimeError("VESC fault detected")

            elapsed = time.monotonic() - start
            duty = min(DUTY, elapsed * RAMP_RATE)

            vesc1.set_duty(duty)
            vesc2.set_duty(duty)

            print(f"Commanded duty: {duty:.3f}")

            print("VESC 1:", vesc1.get_status())
            print("VESC 2:", vesc2.get_status())
            time.sleep(0.05)

    finally:
        print("Stopping both motors...")

        try:
            vesc1.stop()
        finally:
            vesc2.stop()