# JeepBot Drive v1 — Left VESC bench test

Copy the Python files into the existing project (do not overwrite your earlier diagnostic files). Python 3.10+ and pyserial required. Close VESC Tool before opening serial. No CAN, no steering.

```bash
source .venv/bin/activate
python3 -m pip install pyserial
python3 -m unittest -v test_jeepbot_drive.py
python3 run_left.py --seconds 1
# After successful short test and safe supply verification:
python3 run_left.py --seconds 5
```

20% max request, 0.35 duty/s ramp (35 percentage points/s), 5 s total limit including ramp, approximately 20 Hz commands. Duty is not speed. Reverse is disabled by default; only use `--reverse` after separately checking motor direction, reverse limits and power safety. Verify all wheels stationary visually before each run; ERPM can be unavailable in brushed DC mode. Stop requests zero current, not mechanical braking. Do not use active braking or active ramp-down on the lab supply. Ensure supply can safely handle motor transients and possible regeneration, check voltage/current limits, raise wheels, and verify physical E-stop and hardware timeout (including timeout braking configuration). Software cannot stop a disconnected controller. Do not adjust firmware limits through this code. No motor stall detection or verified hardware identity; monitor the wheels and stop immediately if they stall or heat. Code assumes the local serial port and firmware 6.05 telemetry layout already used during testing.

## Future extension
`MotorEndpoint` is the interface for a local or CAN motor. A future `CANVESC` can implement the interface with shared serial transport, verified controller IDs, coordinated polling and a CAN-loss interlock. The blocking bench `run()` must not be called sequentially to steer; implement a shared nonblocking two-side control loop. Active braking and controlled ramp-down require validated power/regen hardware. Direction normalization must be calibrated per side. No closed-loop speed control yet.
