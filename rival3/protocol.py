"""Packets for the command interface (no I/O here).

Every packet is a 65-byte output report: report ID 0, command, arguments.
"""
SIZE = 65
ZONES = ("front", "middle", "rear")  # zone bits 1, 2, 4


CPI_MIN, CPI_MAX, CPI_STEP = 200, 8500, 100
MAX_CPI_LEVELS = 5
# Sensor byte for 200, 300, ... 8500 CPI.
_SENSOR = (
    4, 6, 8, 11, 13, 15, 18, 20, 22, 25, 27, 29, 32, 34,
    36, 39, 41, 43, 46, 48, 50, 52, 55, 57, 59, 62, 64, 66,
    69, 71, 73, 76, 78, 80, 83, 85, 87, 90, 92, 94, 97, 99,
    101, 104, 106, 108, 111, 113, 115, 118, 120, 122, 125, 127, 129, 132,
    134, 136, 139, 141, 143, 146, 148, 150, 153, 155, 157, 160, 162, 164,
    167, 169, 171, 173, 176, 178, 180, 183, 185, 188, 190, 192, 195, 197)
POLLING = {1000: 1, 500: 2, 250: 3, 125: 4}  # Hz -> level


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


def cpi(levels, active=1):
    """Set 1 to 5 CPI levels (X and Y alike). The mouse keeps them."""
    if not 1 <= len(levels) <= MAX_CPI_LEVELS:
        raise ValueError("give 1 to 5 CPI levels")
    if not 1 <= active <= len(levels):
        raise ValueError("the active level must be 1..%d" % len(levels))
    pairs = []
    for value in levels:
        if value not in range(CPI_MIN, CPI_MAX + 1, CPI_STEP):
            raise ValueError("CPI must be 200..8500 in steps of 100: %s" % value)
        pairs += [_SENSOR[(value - CPI_MIN) // CPI_STEP]] * 2
    return _packet(0x34, len(levels), active - 1, *pairs)


def polling(rate):
    if rate not in POLLING:
        raise ValueError("polling rate must be one of %s" % sorted(POLLING))
    return _packet(0x2B, POLLING[rate])


def read_polling():
    return _packet(0xAB)


def save():
    """Write the current settings to the mouse's memory."""
    return _packet(0x11)
