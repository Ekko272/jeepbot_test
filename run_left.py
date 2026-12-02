"""Operator-confirmed, wheels-off-ground test of the local left VESC."""
import argparse
from jeepbot_drive import SerialVESC, JeepBotDrive


def show(command, s):
    print(f'Request {command*100:+5.1f}% | Actual {s.duty*100:+5.1f}% | '
          f'Motor {s.motor_current:+.2f} A | Input {s.input_current:+.2f} A | '
          f'Vin {s.voltage:.1f} V | ERPM {s.erpm} | Fault {s.fault} | Timeout {s.timeout}')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port', default='/dev/cu.usbmodem3041')
    p.add_argument('--duty', type=float, default=0.20)
    p.add_argument('--seconds', type=float, default=1.0)
    p.add_argument('--reverse', action='store_true', help='Only after reverse limits and direction have been verified')
    args = p.parse_args()
    if not 0 < args.duty <= 0.20 or not 0 < args.seconds <= 5:
        p.error('Duty must be (0, 0.20], seconds must be (0, 5]')
    print('Bench only. Steering and right VESC disconnected. Close VESC Tool.')
    print('Verify raised and stationary wheels, power/regen protection, current limits, hardware timeout and physical E-stop.')
    if args.reverse:
        print('Reverse selected. Verify reverse current limits and safe operation first.')
    with SerialVESC(args.port) as vesc:
        drive = JeepBotDrive(vesc, allow_reverse=args.reverse)
        print(drive.get_status())
        print(f'Request: {"reverse" if args.reverse else "forward"}, duty={args.duty:.2f}, total={args.seconds:.1f}s')
        if input('Type TEST only after all safety checks: ') != 'TEST':
            print('Cancelled')
            return
        try:
            action = drive.reverse if args.reverse else drive.forward
            action(args.duty, args.seconds, confirmed_stationary=True, on_status=show)
        except KeyboardInterrupt:
            print('\nInterrupted; stop requested.')
        else:
            print('Finished; zero-current command sent. Verify wheels coast to rest.')


if __name__ == '__main__':
    main()
