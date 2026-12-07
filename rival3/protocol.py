"""Packets for the command interface (no I/O here).

Every packet is a 65-byte output report: report ID 0, command, arguments.
"""
SIZE = 65
ZONES = ("front", "middle", "rear")  # zone bits 1, 2, 4


def _packet(*data):
    return bytes((0,) + data).ljust(SIZE, b"\0")


def parse_color(text):
    """'#ff8800' or 'ff8800' -> (255, 136, 0)."""
    value = text[1:] if text.startswith("#") else text
    if len(value) != 6 or any(c not in "0123456789abcdefABCDEF" for c in value):
        raise ValueError("not an RRGGBB colour: %s" % text)
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def colors(front, middle, rear, brightness=100):
    """Set the three zones. Lasts until the mouse loses power."""
    if not 0 <= brightness <= 100:
        raise ValueError("brightness must be 0..100")
    data = []
    for color in (front, middle, rear):
        data += [round(v * brightness / 100) for v in parse_color(color)]
    return _packet(0x21, 0x07, *data)


FLASHES = ("off", "color", "random")


def click_flash(kind, color="#ffffff"):
    """The short light on every click: off, one colour, or random colours."""
    if kind not in FLASHES:
        raise ValueError("unknown click flash: %s" % kind)
    rgb = parse_color(color) if kind == "color" else (0, 0, 0)
    return _packet(0x26, int(kind != "off"), int(kind == "random"), *rgb)


def release():
    """Give the zones back to the mouse."""
    return _packet(0x22, 0x07)


def builtin_lighting(enabled):
    """Whether the mouse lights up on its own."""
    return _packet(0x27, 1 if enabled else 0)


def save():
    """Write the current settings to the mouse's memory."""
    return _packet(0x11)
