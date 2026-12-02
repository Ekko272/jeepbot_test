
import time
from vesc import VESC

PORT = "/dev/cu.usbmodem3041"

DUTY = 0.20
DURATION = 5.0

motor = VESC(PORT)

try:
    motor.stop()

    if input("Type TEST to start: ") == "TEST":
        start = time.monotonic()

        while time.monotonic() - start < DURATION:
            motor.set_duty(DUTY)

            elapsed = time.monotonic() - start
            print(
                f"Running: {elapsed:.2f}/{DURATION}s",
                end="\r",
                flush=True
            )

            time.sleep(0.02)

except KeyboardInterrupt:
    print("\nInterrupted.")

finally:
    motor.close()
    print("\nStop requested. Connection closed.")
