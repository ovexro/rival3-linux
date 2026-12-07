"""Apply a change and remember it. Shared by the CLI, window and tray."""
from . import device, settings


def change(**changes):
    """Returns (sent, message, values)."""
    values = dict(settings.load(), **changes)
    try:
        device.apply(values)
    except device.DeviceError as e:
        return False, str(e), values
    try:
        settings.save(values)
    except OSError:
        return True, "Sent to mouse, but settings were not saved", values
    return True, "Sent to mouse", values
