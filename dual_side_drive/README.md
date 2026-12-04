# Dual-side drive (bench tests)

Scripts for bringing up **both** VESC motor controllers (left and right side) at once, plus a check for the RC-to-USB joystick bridge. This is the step after the single-side test in the root [README](../README.md) (`run_left.py`).

Everything here is for the **bench only**: wheels raised, lab supply, physical E-stop within reach. Nothing in this folder steers or uses CAN yet.

For step-by-step instructions, see [SETUP.md](SETUP.md).

## Files

| Script | What it does | Moves motors? |
|---|---|---|
| `test_both.py` | Opens both serial ports and closes them again. Checks that the ports exist and nothing else (such as VESC Tool) is holding them. | No |
| `test_communication.py` | Asks each VESC for one telemetry packet and prints it (voltage, currents, duty, ERPM, fault, timeout, kill switch). | No |
| `run_both.py` | Checks both VESCs for faults, asks you to type `YES`, then ramps both motors to the same duty, holds, and stops. | **Yes** |
| `test_controller.py` | Lists joysticks seen by `pygame` and prints axis and button values every 0.2 s. Use it to check the Arduino joystick bridge (`Arduino/main.cpp`). | No |

The VESC scripts import `SerialVESC` from `../jeepbot_drive.py`, so keep this folder inside the repo.

## How it fits together

```
RC transmitter ──SBUS──> Arduino (main.cpp) ──USB HID joystick──> laptop (pygame)
                                                                     │
                                       laptop ──USB serial──> left VESC  ──> left motors
                                              └─USB serial──> right VESC ──> right motors
```

The controller path and the motor path are **not connected yet**. `test_controller.py` only reads the joystick; `run_both.py` only runs a fixed duty profile.

## Settings in `run_both.py`

These are constants at the top of the file. Edit them there; there are no command-line flags.

| Constant | Value | Meaning |
|---|---|---|
| `PORT1`, `PORT2` | `/dev/cu.usbmodem4`, `/dev/cu.usbmodem3041` | Serial ports for the two VESCs. These differ between machines and can change when you re-plug. |
| `DUTY` | `0.15` | Target duty (15%). `SerialVESC.set_duty` refuses anything above 0.20. |
| `RAMP_RATE` | `0.35` | Duty per second during ramp-up. 0.15 is reached in about 0.43 s. |
| `DURATION` | `10` | Total run time in seconds, ramp included. |

Commands go out about every 50 ms, plus the time for the two telemetry reads.

## Safety behaviour

- Before starting, both VESCs must report `fault == 0` and `kill_switch == False`. Older firmware that does not report a kill-switch state (`None`) is also rejected.
- Both are checked again on every loop. Any fault, kill switch, or serial error stops the run.
- On exit, for any reason including Ctrl+C, the script sends **zero current** to VESC 1 and then VESC 2. The second stop is sent even if the first one fails.
- Stop means zero current, so the wheels **coast**. There is no active braking. Do not add braking while running on the lab supply.
- Software cannot stop a VESC whose cable is unplugged. Rely on the hardware timeout and the physical E-stop.

## Known limitations

Read these before running `run_both.py`:

- **It does not use `JeepBotDrive`.** It calls `SerialVESC` directly, so it skips some of the single-side guardrails:
  - **Run time.** `run_left.py` caps runs at 5 s; `DURATION = 10` here is twice that.
  - **Timeout check.** It does not abort if a VESC reports a controller timeout during the run.
  - **Direction.** It does not calibrate direction per side.
  - **Wheel check.** There is no code check that the wheels are stationary. Typing `YES` is the only confirmation.
- **Same sign on both sides.** Both VESCs get the same positive duty. If the motors are mounted mirror-image, one side will spin backwards. Check this on the bench before the wheels touch the ground.
- **No left/right labels.** `PORT1` and `PORT2` are just two ports. Write down which physical side each one drives.
- **Fixed ports.** Every script has the port paths typed in, so edit all three VESC scripts if yours differ.
- **Sequential, not simultaneous.** The two VESCs are commanded one after the other on separate serial links, a few milliseconds apart.
- **Joystick axis order is not documented.** The Arduino reports X, Y, Rx, Ry, Throttle and Rudder, but `pygame` may number them differently on each OS. Record the order with `test_controller.py`; see [SETUP.md](SETUP.md).
