# Dual-side drive — setup guide

Step-by-step bring-up of both VESCs and the joystick bridge on the bench. Do the steps in order; each one checks something the next relies on. For what each script does and its limits, see [README.md](README.md).

## 0. Before you start

You need:

- Both VESCs flashed with the firmware already used for the left-side test (6.05; the telemetry parser depends on its layout).
- `run_left.py` already passed on the left VESC (see the root [README](../README.md)).
- Two USB cables, one per VESC.
- For the controller check: the Arduino flashed with `Arduino/main.cpp`, and the RC receiver's SBUS output connected to it.
- Physical safety: wheels off the ground, physical E-stop within reach, supply current limit set, VESC hardware timeout configured.

## 1. Python environment

From the repo root:

```bash
source .venv/bin/activate
python3 -m pip install pyserial pygame
```

`pyserial` is used by the VESC scripts. `pygame` is used only by `test_controller.py`.

## 2. Find the serial ports

Plug in **one** VESC at a time so you know which port belongs to which side:

```bash
ls /dev/cu.usbmodem*
```

Plug in the left VESC, run the command, and note the new entry. Then do the same for the right VESC. Write both down, for example:

| Side | Port |
|---|---|
| Left | `/dev/cu.usbmodem3041` |
| Right | `/dev/cu.usbmodem4` |

Ports can change when you re-plug or use a different USB hub, so check again if a script cannot open one.

## 3. Set the ports in the scripts

The ports are typed into each script. Open these files and set `PORT1` and `PORT2` to your values:

- `dual_side_drive/test_both.py`
- `dual_side_drive/test_communication.py`
- `dual_side_drive/run_both.py`

Use the same order in all three. `PORT1` = left and `PORT2` = right keeps the output easy to read.

## 4. Close VESC Tool

Only one program can hold a serial port. Quit VESC Tool, and any serial monitor, before going on.

## 5. Check that both ports open

```bash
python3 dual_side_drive/test_both.py
```

Expected:

```
VESC 1 connected!
VESC 2 connected!
Both serial ports are open!
```

If it fails:

- **`could not open port` / `No such file`:** the port path is wrong or the cable is unplugged. Go back to step 2.
- **`Resource busy`:** another program has the port open. Go back to step 4.

## 6. Check telemetry from both VESCs

Power the VESCs from the bench supply, then:

```bash
python3 dual_side_drive/test_communication.py
```

You should see one `MotorStatus(...)` per VESC, followed by `Both VESCs responding successfully!`. Check each one:

- `voltage` matches the supply.
- `fault=0`.
- `kill_switch=False`. If it shows `None`, the firmware is not reporting status and `run_both.py` will refuse to start.
- `duty` and the currents are close to 0.

If it fails:

- **`Missing or unexpected short-packet header`:** the VESC is not answering. Check that it is powered, the baud rate is 115200, and it is on the expected firmware.
- **`CRC mismatch` / `Incomplete or invalid packet`:** noisy or interrupted link. Try another cable or USB port.
- **`Unexpected VESC telemetry`:** the firmware's packet layout is different. Do not continue until this is resolved.

## 7. Run both motors (bench only)

1. Check the settings at the top of `run_both.py`. The default is `DUTY = 0.15` and `DURATION = 10`. For a first run, lower `DURATION` to `1`–`2` seconds.
2. Raise the wheels and make sure they are not moving.
3. Have the E-stop in hand.
4. Run:

   ```bash
   python3 dual_side_drive/run_both.py
   ```

5. The script prints both statuses. Type `YES` (capitals) only if everything is safe. Anything else cancels.
6. Watch the wheels:
   - **Both sides spin.** If only one spins, stop and check wiring and that side's port.
   - **Direction.** Write down whether each side turns forward or backward. If they are mirrored, one side needs its duty sign flipped. This is not handled in software yet.
   - **Stall or heat.** If anything stalls, heats up, or sounds wrong, press the E-stop or Ctrl+C.
7. At the end the script prints `Stopping both motors...` and the wheels coast to a stop. Confirm both have stopped before you touch anything.

Ctrl+C at any point sends zero current to both VESCs.

## 8. Check the controller (optional, independent of the motors)

With the Arduino plugged in over USB and the RC transmitter on:

```bash
python3 dual_side_drive/test_controller.py
```

It prints the controller name, the number of axes and buttons, then a live line such as:

```
Axes: [0.0, -0.002, 0.0, 0.0, -1.0, -1.0] | Buttons: [0, 0, 0, ...]
```

Move each stick and switch one at a time and write down which number changes. What the Arduino sends:

| Transmitter input | Joystick output (from `main.cpp`) |
|---|---|
| Sticks (SBUS channels 0–3) | Axes X, Y, Rx, Ry |
| Left and right 3-position switches (channels 5, 6) | Throttle and Rudder axes |
| Left button (channel 4) | Button 0 |
| Right button (channel 7) | Button 1 |
| SE button (channel 8) with left/right switch position | One of buttons 2–10: `2 + leftPos*3 + rightPos`, where DOWN=0, MID=1, UP=2 |

`pygame` may number the axes differently from that list, so record the actual order. Any future code that drives the motors from the controller will need it.

If it prints `No controller detected!`, check the USB cable and that the Arduino is running the joystick firmware. Joystick boards (such as a Leonardo or Pro Micro) appear as a game controller, not as a serial port.

Press Ctrl+C to exit.

## Quick reference

```bash
source .venv/bin/activate
ls /dev/cu.usbmodem*                            # find ports, then edit PORT1/PORT2
python3 dual_side_drive/test_both.py            # ports open?
python3 dual_side_drive/test_communication.py   # telemetry OK, fault=0, kill_switch=False?
python3 dual_side_drive/run_both.py             # motors: wheels up, E-stop ready, type YES
python3 dual_side_drive/test_controller.py      # joystick axes/buttons
```
