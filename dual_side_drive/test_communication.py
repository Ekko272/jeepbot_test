import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from jeepbot_drive import SerialVESC

PORT1 = "/dev/cu.usbmodem4"
PORT2 = "/dev/cu.usbmodem3041"

with SerialVESC(PORT1) as vesc1, SerialVESC(PORT2) as vesc2:

    print("VESC 1:")
    print(vesc1.get_status())

    print("\nVESC 2:")
    print(vesc2.get_status())

    print("\nBoth VESCs responding successfully!")