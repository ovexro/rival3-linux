"""hidraw access to the mouse's command interface (standard library only)."""
import glob
import os
import select

from . import protocol

HID_ID = "HID_ID=0003:00001038:00001870"
# Report descriptor of the command interface (usage page 0xFFC0).
DESCRIPTOR = bytes.fromhex(
    "06 c0 ff 09 01 a1 01 06 c1 ff 15 00 26 ff 00 75 08 09 f0 95 40 81 02"
    "09 f1 95 40 91 02 09 f2 96 02 02 b1 02 c0")


class DeviceError(Exception):
    pass


def find_node(sysfs="/sys/class/hidraw"):
    """Return (device node, identity that changes on every replug) or None."""
    for node in sorted(glob.glob(sysfs + "/hidraw*")):
        try:
            with open(node + "/device/uevent") as f:
                if HID_ID not in f.read().splitlines():
                    continue
            with open(node + "/device/report_descriptor", "rb") as f:
                if f.read() != DESCRIPTOR:
                    continue
        except OSError:
            continue
        return ("/dev/" + os.path.basename(node),
                os.path.realpath(node + "/device"))
    return None


def _exchange(fd, packet):
    while select.select([fd], [], [], 0)[0]:  # drop anything already queued
        os.read(fd, 64)
    os.write(fd, packet)
    if not select.select([fd], [], [], 1.0)[0]:
        # the answer to save (0x11) has not been checked; do not require it
        if packet[1] == 0x11:
            return
        raise DeviceError("the mouse did not answer")
    reply = os.read(fd, 64)
    if reply[0] != packet[1] or (packet[1] != 0x11 and reply[1] != 0):
        raise DeviceError("unexpected answer: %s" % reply[:4].hex(" "))


def _open():
    found = find_node()
    if not found:
        raise DeviceError("SteelSeries Rival 3 Gen 2 (1038:1870) not found")
    try:
        return os.open(found[0], os.O_RDWR | os.O_NONBLOCK)
    except PermissionError:
        raise DeviceError("no permission for %s (install the udev rule)"
                          % found[0])
    except OSError as e:
        raise DeviceError("cannot open the mouse: %s" % e)


def send(packets):
    fd = _open()
    try:
        for packet in packets:
            _exchange(fd, packet)
    except OSError as e:
        raise DeviceError("USB error: %s" % e)
    finally:
        os.close(fd)


def read_polling():
    """The mouse's current polling rate in Hz."""
    fd = _open()
    try:
        while select.select([fd], [], [], 0)[0]:
            os.read(fd, 64)
        os.write(fd, protocol.read_polling())
        if select.select([fd], [], [], 1.0)[0]:
            reply = os.read(fd, 64)
            for rate, level in protocol.POLLING.items():
                if reply[:2] == bytes((0xAB, level)):
                    return rate
        raise DeviceError("could not read the polling rate")
    except OSError as e:
        raise DeviceError("USB error: %s" % e)
    finally:
        os.close(fd)


def packets(values, persist):
    """Packets for the given settings.

    persist is True for a choice made by the user and False when re-applying
    after a replug, so the mouse's memory is not rewritten each time.
    """
    mode = values["mode"]
    flash = []
    if values["flash"] != "keep":
        flash = [protocol.click_flash(values["flash"], values["flash_color"])]
    if mode == "color":
        return flash + [protocol.colors(values["front"], values["middle"],
                                        values["rear"], values["brightness"])]
    if mode == "off":
        dark = protocol.colors("000000", "000000", "000000")
        if not persist:
            return flash + [dark]
        return [dark, protocol.builtin_lighting(False)] + flash + [
            protocol.save()]
    if mode == "default":
        if not persist:
            return flash  # the mouse already does the rest by itself
        return [protocol.builtin_lighting(True), protocol.release()] + flash + [
            protocol.save()]
    raise ValueError("unknown mode: %s" % mode)


def apply(values, persist=True):
    data = packets(values, persist)  # validate before touching the device
    if data:
        send(data)
