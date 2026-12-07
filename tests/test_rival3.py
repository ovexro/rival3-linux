import os
import tempfile
import unittest
from unittest import mock

from rival3 import cli, control, device, protocol, settings


def packet(text):
    return bytes.fromhex(text).ljust(65, b"\0")


class Protocol(unittest.TestCase):
    def test_packets_confirmed_on_hardware(self):
        self.assertEqual(protocol.colors("ff0000", "00ff00", "0000ff"),
                         packet("00 21 07 ff0000 00ff00 0000ff"))
        self.assertEqual(protocol.release(), packet("00 22 07"))
        self.assertEqual(protocol.builtin_lighting(False), packet("00 27 00"))
        self.assertEqual(protocol.save(), packet("00 11"))

    def test_brightness_and_bad_values(self):
        self.assertEqual(protocol.colors("#ffffff", "#000000", "#000000", 50),
                         packet("00 21 07 808080"))
        for bad in ("fff", "gggggg", "+1+1+1", "##ffffff"):
            with self.assertRaises(ValueError):
                protocol.parse_color(bad)

    def test_memory_is_written_only_on_a_user_choice(self):
        for mode in settings.MODES:
            values = dict(settings.DEFAULTS, mode=mode)
            commands = [p[1] for p in device.packets(values, persist=False)]
            self.assertNotIn(0x11, commands)
        off = device.packets(dict(settings.DEFAULTS, mode="off"), persist=True)
        self.assertEqual([p[1] for p in off], [0x21, 0x27, 0x11])


class ClickFlash(unittest.TestCase):
    def test_packets(self):
        self.assertEqual(protocol.click_flash("color", "ff0000"),
                         packet("00 26 01 00 ff0000"))
        self.assertEqual(protocol.click_flash("random"), packet("00 26 01 01"))
        self.assertEqual(protocol.click_flash("off"), packet("00 26"))

    def test_first_run_sends_nothing_by_itself(self):
        self.assertEqual(device.packets(settings.DEFAULTS, persist=False), [])

    def test_flash_is_set_before_saving(self):
        values = dict(settings.DEFAULTS, mode="off", flash="off")
        self.assertEqual([p[1] for p in device.packets(values, persist=True)],
                         [0x21, 0x27, 0x26, 0x11])

    def test_cli(self):
        self.assertEqual(cli.changes(cli.parse(["flash", "00FF00"])),
                         {"flash": "color", "flash_color": "#00ff00"})
        self.assertEqual(cli.changes(cli.parse(["flash", "off"])),
                         {"flash": "off"})


class Sensitivity(unittest.TestCase):
    def test_packets_confirmed_on_hardware(self):
        self.assertEqual(protocol.cpi([400]), packet("00 34 01 00 08 08"))
        self.assertEqual(protocol.cpi([800, 3200]),
                         packet("00 34 02 00 12 12 49 49"))
        self.assertEqual(protocol.polling(125), packet("00 2b 04"))
        self.assertEqual(protocol.polling(1000), packet("00 2b 01"))
        self.assertEqual(protocol.cpi([200, 8500], 2),
                         packet("00 34 02 01 04 04 c5 c5"))

    def test_bad_values_send_nothing(self):
        with mock.patch.object(device, "send") as send:
            for args in (([150],), ([8600],), ([850],), ([],), ([400] * 6,),
                         ([400], 2)):
                self.assertFalse(control.performance(*args)[0])
            send.assert_not_called()

    def test_lighting_never_touches_sensitivity(self):
        for mode in settings.MODES:
            for persist in (True, False):
                values = dict(settings.DEFAULTS, mode=mode, flash="off")
                commands = {p[1] for p in device.packets(values, persist)}
                self.assertFalse(commands & {0x2B, 0x34})


class Files(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": tmp.name})
        env.start()
        self.addCleanup(env.stop)

    def test_round_trip_and_bad_values(self):
        self.assertEqual(settings.load(), settings.DEFAULTS)
        settings.save({"mode": "color", "front": 5, "brightness": 400,
                       "rear": "#010203"})
        self.assertEqual(settings.load(), dict(
            settings.DEFAULTS, mode="color", rear="#010203"))
        self.assertEqual(os.listdir(os.path.dirname(settings.path())),
                         ["settings.json"])

    def test_cli_one_or_three_colours(self):
        self.assertEqual(cli.changes(cli.parse(["color", "FF0000"]))["rear"],
                         "#ff0000")
        with mock.patch("sys.stderr"), self.assertRaises(SystemExit):
            cli.parse(["color", "ff0000", "00ff00"])


if __name__ == "__main__":
    unittest.main()
