"""Apply a change and remember it. Shared by the CLI, window and tray."""
from . import device, protocol, settings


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


def performance(cpi=None, active=1, polling=None):
    """Send CPI levels and/or polling rate. Returns (sent, message)."""
    packets, changes = [], {}
    try:
        if cpi is not None:
            packets.append(protocol.cpi(cpi, active))
            changes.update(cpi=list(cpi), cpi_active=active)
        if polling is not None:
            packets.append(protocol.polling(polling))
            changes["polling"] = polling
        device.send(packets + [protocol.save()])
    except (ValueError, device.DeviceError) as e:
        return False, str(e)
    try:
        settings.save(dict(settings.load(), **changes))
    except OSError:
        return True, "Sent to mouse, but settings were not saved"
    return True, "Saved in the mouse"
