import serial

PORT1 = "/dev/cu.usbmodem4"
PORT2 = "/dev/cu.usbmodem3041"

with serial.Serial(PORT1, 115200, timeout=1) as vesc1:
    print("VESC 1 connected!")

    with serial.Serial(PORT2, 115200, timeout=1) as vesc2:
        print("VESC 2 connected!")
        print("Both serial ports are open!")