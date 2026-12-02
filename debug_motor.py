
import serial
import struct
import binascii
import time

PORT = "/dev/cu.usbmodem3041"
DUTY = 0.20
DURATION = 10.0

COMM_GET_VALUES = 4
COMM_SET_DUTY = 5
COMM_SET_CURRENT = 6
COMM_ALIVE = 30


def send_packet(s, payload):
    crc = binascii.crc_hqx(payload, 0)

    packet = (
        bytes([2, len(payload)])
        + payload
        + struct.pack(">H", crc)
        + bytes([3])
    )

    if s.write(packet) != len(packet):
        raise IOError("Incomplete write")


def set_duty(s, duty):
    if not -0.20 <= duty <= 0.20:
        raise ValueError("Duty exceeds limit")

    payload = struct.pack(
        ">Bi",
        COMM_SET_DUTY,
        int(duty * 100000)
    )
    send_packet(s, payload)


def stop(s):
    send_packet(s, struct.pack(
        ">Bi", COMM_SET_CURRENT, 0
    ))


def get_values(s):
    send_packet(s, bytes([COMM_GET_VALUES]))

    header = s.read(2)

    if len(header) != 2 or header[0] != 2:
        raise IOError("Invalid response header")

    length = header[1]
    response = s.read(length + 3)

    if len(response) != length + 3:
        raise IOError("Incomplete response")

    payload = response[:length]
    crc = int.from_bytes(response[length:length+2], "big")

    if response[-1] != 3:
        raise IOError("Invalid packet ending")

    if binascii.crc_hqx(payload, 0) != crc:
        raise IOError("CRC mismatch")

    if len(payload) < 54 or payload[0] != 4:
        raise IOError("Invalid telemetry")

    motor_current = struct.unpack_from(
        ">i", payload, 5
    )[0] / 100

    duty = struct.unpack_from(
        ">h", payload, 21
    )[0] / 1000

    rpm = struct.unpack_from(
        ">i", payload, 23
    )[0]

    voltage = struct.unpack_from(
        ">h", payload, 27
    )[0] / 10

    fault = payload[53]
    status = payload[73] if len(payload) >= 74 else None

    return {
        "voltage": voltage,
        "current": motor_current,
        "duty": duty,
        "rpm": rpm,
        "fault": fault,
        "timeout": bool(status & 1) if status is not None else None,
        "kill_switch": bool(status & 2) if status is not None else None
    }


def print_values(v):
    print(
        f"Voltage: {v['voltage']:.1f} V | "
        f"Current: {v['current']:.2f} A | "
        f"Duty: {v['duty'] * 100:.1f}% | "
        f"ERPM: {v['rpm']} | "
        f"Fault: {v['fault']} | "
        f"Timeout: {v['timeout']} | "
        f"Kill: {v['kill_switch']}"
    )


with serial.Serial(
    PORT,
    115200,
    timeout=0.1,
    write_timeout=0.1
) as s:

    time.sleep(0.5)
    s.reset_input_buffer()

    try:
        print("Connected to VESC")
        print("Initial telemetry:")

        initial = get_values(s)
        print_values(initial)

        if initial["fault"] or initial["kill_switch"]:
            raise RuntimeError("VESC fault or kill switch active")

        if input("Type TEST to start: ") != "TEST":
            raise SystemExit

        initial = get_values(s)

        if initial["fault"] or initial["kill_switch"]:
            raise RuntimeError("VESC not ready")

        print("\nStarting motor test...")

        start = time.monotonic()

        while time.monotonic() - start < DURATION:

            send_packet(s, bytes([COMM_ALIVE]))
            set_duty(s, DUTY)

            values = get_values(s)
            print_values(values)

            if values["fault"] or values["kill_switch"]:
                print("Fault detected. Stopping.")
                break

            time.sleep(0.05)

    except KeyboardInterrupt:
        print("Interrupted")

    finally:
        stop(s)
        print("Stop command sent.")
