import argparse
import sys

from . import control, device, protocol, settings


def color(text):
    try:
        return "#%02x%02x%02x" % protocol.parse_color(text)
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e))


def flash(text):
    return text if text in ("off", "random", "keep") else color(text)


def parse(argv):
    p = argparse.ArgumentParser(
        prog="rival3",
        description="Control SteelSeries Rival 3 Gen 2 lighting.")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("off", help="lights off (saved in the mouse)")
    sub.add_parser("default", help="the mouse's own lighting (saved in it)")
    c = sub.add_parser("color", help="one colour, or front middle rear")
    c.add_argument("colors", nargs="+", type=color, metavar="RRGGBB")
    c.add_argument("--brightness", type=int, choices=range(101),
                   metavar="0..100")
    f = sub.add_parser("flash", help="light on every click")
    f.add_argument("flash", type=flash, metavar="off|random|keep|RRGGBB")
    d = sub.add_parser("cpi", help="1 to 5 CPI levels (saved in the mouse)")
    d.add_argument("levels", nargs="+", type=int, metavar="CPI")
    d.add_argument("--active", type=int, default=1, metavar="1..5")
    r = sub.add_parser("polling", help="show or set the polling rate")
    r.add_argument("rate", nargs="?", type=int,
                   choices=sorted(protocol.POLLING))
    sub.add_parser("apply", help="send the saved settings again")
    args = p.parse_args(argv)
    if args.command == "color" and len(args.colors) not in (1, 3):
        p.error("give one colour or three")
    return args


def changes(args):
    if args.command == "flash":
        if args.flash.startswith("#"):
            return {"flash": "color", "flash_color": args.flash}
        return {"flash": args.flash}
    if args.command != "color":
        return {"mode": args.command}
    front, middle, rear = args.colors * (3 // len(args.colors))
    result = {"mode": "color", "front": front, "middle": middle, "rear": rear}
    if args.brightness is not None:
        result["brightness"] = args.brightness
    return result


def main(argv=None):
    args = parse(argv)
    if args.command == "apply":
        try:
            device.apply(settings.load(), persist=False)
        except device.DeviceError as e:
            sys.exit("rival3: %s" % e)
        return
    if args.command == "polling" and args.rate is None:
        try:
            print("%d Hz" % device.read_polling())
        except device.DeviceError as e:
            sys.exit("rival3: %s" % e)
        return
    if args.command in ("cpi", "polling"):
        if args.command == "cpi":
            sent, message = control.performance(args.levels, args.active)
        else:
            sent, message = control.performance(polling=args.rate)
        if not sent:
            sys.exit("rival3: %s" % message)
        print(message + ".")
        return
    sent, message, _values = control.change(**changes(args))
    if not sent:
        sys.exit("rival3: %s" % message)
    print(message + ".")


if __name__ == "__main__":
    main()
