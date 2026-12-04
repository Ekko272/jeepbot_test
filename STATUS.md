# JeepBot project status

Last updated: 2026-12-04, at the end of ECE191 Fall 2026 (Group 3).

This page is the hand-off for the next team: where the JeepBot stands, what works, what is left, and the problems we know about. The details come from the final presentation (`ECE191_JeepBot_Final_12_04_26.pdf`) and from this repo.

## Summary

The JeepBot now has **two drive VESCs**, one for the left wheels and one for the right. Both sides have been run from Python on the bench, with each VESC on its own USB cable. The rear LEDs and the beacon work, and the back-panel wiring has been cleaned up.

The robot does **not** drive under joystick or autonomous control yet. The next big step is to put both VESCs on one **CAN bus**, so the Jetson can drive each side independently and turn by skid steering.

## Done

### Electrical and wiring

- **New schematic.** The left and right sides each have their own VESC (HW-014-L, HW-014-R). The Raspberry Pi was replaced with a Jetson Orin Nano. Two rear LEDs were added.
- **Drive motors.** New wires were soldered to all four motors. The two motors on each side are joined with a Y-connection to one VESC.
- **VESC power.** Each drive VESC has its own positive/negative XT60 cable from the front 12 V PDB.
- **Back panel.** Rewired and reorganised so it is easier to demonstrate and troubleshoot.
- **Rear LEDs and beacon.** The lights run off the 12 V PDB through a relay. Arduino pin 9 drives the relay and is set HIGH at boot, so the lights are on whenever the bot has power. The lights were changed from flashing to solid.
- **Inventory and cable schedule.** Every part has an HW-xxx ID and every cable a P/S/U/E ID (see the presentation). This list is not in the repo yet.

### Drive software (this repo)

| Item | Where | Status |
|---|---|---|
| Single-VESC serial driver with telemetry and safety limits | `jeepbot_drive.py` | Working. Has unit tests in `test_jeepbot_drive.py`. |
| Left-side bench test (forward and reverse) | `run_left.py` | Working on the robot. |
| Both sides over two USB cables | `dual_side_drive/` | Working on the bench. See [dual_side_drive/README.md](dual_side_drive/README.md). |
| Joystick check for the RC-to-USB bridge | `dual_side_drive/test_controller.py` | Reads the controller; not connected to the motors. |
| Early test scripts | `vesc.py`, `test_motor.py`, `debug_motor.py` | Superseded by `jeepbot_drive.py`. Kept for reference. |

### VESC configuration

The drive motors would not turn at first. The wheels stayed still with the actual duty stuck near 2% and about 1.19 A of motor current. The cause was the factory **Motor Current Max** of 1 A. We changed these settings in VESC Tool for bench testing on the 16 V lab supply:

| Parameter | Factory | Bench setting |
|---|---|---|
| Motor Current Max | 1 A | 2 A |
| Motor Current Max Brake | -60 A | 0 A |
| Battery Current Max Regen | -60 A | 0 A |

> These are **bench-only** values. 2 A is far too little to drive the robot under load, and with brake and regen at 0 A there is no electrical braking. Choose and validate real values before running on the battery or on the ground.

### Arduino (RC receiver to USB joystick)

`Arduino/main.cpp` reads SBUS from the RC receiver and acts as a USB joystick:

- The sticks become the X, Y, Rx and Ry axes.
- The two 3-position switches become the Throttle and Rudder axes.
- The left and right buttons become buttons 0 and 1.
- The SE button combined with the switch positions becomes one of buttons 2–10.

Pin 8 goes HIGH while either button is pressed. Pin 9 drives the light relay.

### Steering VESC

- We replaced the Flipsky steering VESC with an Autoro and copied over `motor.xml` and `app.xml`.
- The Autoro had **encoder bugs**, so the old VESC is the one installed now (see Known issues).

### 3D-printed parts (`CAD/`)

| File | Status |
|---|---|
| `VESC Mount V1.stl` | Printed and installed |
| `CAN Mount V1.stl` | Printed and installed |
| `Relay Case V1.stl` | Printed and installed |
| `Top Beacon Mount V1.stl` and `Bottom Beacon Mount V1.stl` | Printed and installed |
| `LED Headlights V1.stl` | Designed. The headlights are not mounted or wired yet. |

The Jetson Orin Nano case is a public MakerWorld model and is not in the repo.

## To do

Highest priority first.

### 1. CAN bus for the drive VESCs

The goal is one USB cable from the Jetson and both VESCs on a shared CAN bus.

1. Connect the USB-CAN adapter to a Jetson USB port with a data cable.
2. Run the main Belden cable from the adapter to VESC M Left, then on past VESC M Right.
3. Near each VESC, join H, L and reference ground in separate WAGOs. Each WAGO takes the incoming cable, the outgoing cable and the VESC's short pigtail.
4. Plug each pigtail into the VESC's CAN socket. Match H, L and ground by pin position, and insulate the unused 5 V wire. Check where ground is on the adapter's CAN side before connecting it.
5. Give each VESC a unique CAN ID in VESC Tool.
6. In software, add a CAN implementation of `MotorEndpoint` (see the root [README](README.md)). It needs verified controller IDs, coordinated polling, and an interlock that stops the motors if CAN is lost.

**Blocked on:** the CAN cable and the main cable, which have not been bought yet.

### 2. Skid steering

- One non-blocking control loop that commands both sides together. Do not call the bench `run()` one side after the other.
- **Straight:** both sides at the same speed.
- **Turning:** the inside wheels slower, the outside wheels faster.
- **Pivot:** the two sides in opposite directions, where the drivetrain and the ground allow it.
- Calibrate direction for each side, since one side probably needs its sign flipped.
- **Mechanical:** lock the front wheels straight for skid steering. Four-wheel drive on its own does not need the steering mechanism replaced.

### 3. Connect the controller to the drive

Map the joystick axes recorded with `test_controller.py` to left/right duty commands, with a deadman and a timeout. Then demonstrate RC driving.

### 4. Autonomy (planned, not started)

These items from the original plan have not started:

- Demonstrate RC and GPS-based autonomous driving.
- Autonomous driving with obstacle avoidance.
- Autonomous driving with skid steering and obstacle avoidance.

### 5. Other hardware

- **Jetson Wi-Fi antennas.** With the Jetson unplugged, move the two internal antenna leads (MAIN and AUX) on the Wi-Fi card, which sits below the KingSpec SSD, to the 0.5 m cables we ordered. Mount the external antennas upright. Then compare signal strength and dropouts along the same route before and after.
- **8-channel relay** to replace the current relays.
- **Front headlights.** Mount them using `CAD/LED Headlights V1.stl` and wire them to the relay.
- **RGB LEDs, with modes selectable from software.** Right now the lights are simply on or off.
- **Wireless link from the controller to the Arduino.**
- **Second robot.** Copy the cables, wiring and PDBs (in progress).
- **Software docs.** Update the documentation for the older software repository (planned, not done).

## Known issues

### Hardware

| Issue | Impact | Notes |
|---|---|---|
| Back PDB not working properly | Power distribution on the back panel | Needs diagnosis. |
| Encoder bugs on the new Autoro steering VESC | Steering | The old Flipsky VESC is in use for now. |
| VESC relay problems | Reported during the quarter | Check before relying on the E-stop path. |
| Jetson hardware problems | Reported during the quarter | Check that it boots and that its peripherals work. |
| Bench current limits are on the drive VESCs | The robot cannot drive under load and has no electrical braking | See VESC configuration above. |

### Software and repo

| Issue | Where | Notes |
|---|---|---|
| `utils/SBusTracker.h` is missing | `Arduino/main.cpp` | The firmware includes it, but it is not in the repo, so the firmware will not build from here. There is no `platformio.ini` either. Find the original and commit it. |
| `run_both.py` runs for 10 s and skips the `JeepBotDrive` safety checks | `dual_side_drive/run_both.py` | No timeout abort and no per-side direction. See [dual_side_drive/README.md](dual_side_drive/README.md). |
| Serial ports typed into the scripts | All VESC scripts | `/dev/cu.usbmodem*` paths differ between machines. |
| Python version mismatch | `README.md` and `.venv` | The README says 3.10+, but the committed venv is 3.9. |
| Generated files committed | Repo root | `.venv/`, `__pycache__/` and `.DS_Store` are tracked and there is no `.gitignore`. |
| Joystick comments are out of date | `Arduino/main.cpp`, `Joystick_` constructor | The comments say "No Rx, Ry" and "No rudder or throttle", but those axes are enabled. |
| Pin 8's job is not documented | `Arduino/main.cpp` | It goes HIGH while a button is pressed. It probably drives the relay (HW-033) on the wireless E-stop path. Check the wiring and document it. |

## Safety reminders for the next team

- Test with the wheels off the ground and the physical E-stop within reach until closed-loop control and the CAN-loss interlock exist.
- A stop command sends zero current, so the wheels coast. Do not turn on braking or regen while on the lab supply.
- Software cannot stop a VESC that has been disconnected. Configure the VESC hardware timeout.
