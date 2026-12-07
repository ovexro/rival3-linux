# rival3-linux

[![tests](https://github.com/ovexro/rival3-linux/actions/workflows/tests.yml/badge.svg)](https://github.com/ovexro/rival3-linux/actions/workflows/tests.yml)

Unofficial Linux tool to control the lighting, CPI and polling rate
of the **SteelSeries Rival 3 Gen 2** wired mouse (USB `1038:1870`). Not affiliated with SteelSeries.
The wireless and first-generation Rival 3 are different devices and are not
supported.

![Lighting](docs/screenshot.png) ![Sensitivity](docs/sensitivity.png)

## Install

    git clone https://github.com/ovexro/rival3-linux.git
    cd rival3-linux
    ./install.sh

No `git`? Download the ZIP from the
[latest release](https://github.com/ovexro/rival3-linux/releases/latest),
unzip it, and run `sh install.sh` in that folder.

Run it as your normal user. It asks for your password once, to add a udev rule
so the tool works without `sudo`.

Requirements: Linux with Python 3. The window also needs PyGObject and GTK 3
(`sudo apt install python3-gi gir1.2-gtk-3.0`). The udev rule relies on
systemd-logind (`uaccess`).

## Use

Open **Rival 3** from the application menu, or from a terminal:

    rival3 off
    rival3 color ff6a00
    rival3 color ff0000 00ff00 0000ff --brightness 60
    rival3 default
    rival3 flash off          # or: random, keep, a colour such as 00ff00

    rival3 cpi 800 1600 3200 --active 2
    rival3 polling            # show it
    rival3 polling 500        # 125, 250, 500 or 1000

CPI levels (1 to 5, 200 to 8500 in steps of 100) are kept by the mouse and are
sent only when you ask. The mouse cannot report them, so note what you want.

The three zones are front (near the fingers), middle and rear (under the palm).
**Click flash** is the short light on every click; `Unchanged` leaves it alone.

`off` and `default` are saved in the mouse. Colours are not: they are sent
again after a replug or resume while the window or tray icon is running, so
enable **Start at login** in the tray menu.

If the command is not found, log out and in again, or use
`~/.local/bin/rival3`.

## Tray icon

On desktops with XApp status icons (tested on Cinnamon), closing the window
keeps the tool in the tray. Left click shows or hides the window; right click
changes lighting and click flash at once, toggles **Start at login**, or quits.
Without a tray, closing the window quits.

## Uninstall

    ./uninstall.sh

## Troubleshooting

- *no permission*: unplug the mouse and plug it back in.
- *not found*: check that `lsusb` lists `1038:1870`.

## Status

Tested on one unit with firmware 1.1.5, on Linux Mint.

| Feature | State |
|---|---|
| Zone colours, off, mouse default | Confirmed |
| Off after replugging | Kept by the mouse |
| Colours after replugging | Sent again by the tool, confirmed |
| Tray menu | Confirmed |
| Click flash: off, colour, random | Confirmed |
| Start at login | Confirmed |
| Colours after suspend | Not confirmed yet |
| Polling rate | Confirmed by measuring 1000 and 125 Hz |
| CPI levels and the CPI button | Confirmed; levels are kept after replugging |
| Button mapping | Not implemented |

## Protocol

65-byte output reports on interface 3 (usage page `0xFFC0`), report ID 0:

| Bytes | Meaning |
|---|---|
| `21 07` + 3 x RGB | colour of the front, middle and rear zones |
| `22 07` | give the zones back to the mouse |
| `26 on random R G B` | click flash |
| `27 00` / `27 01` | built-in lighting off / on |
| `2B level` | polling: 1 = 1000, 2 = 500, 3 = 250, 4 = 125 Hz |
| `AB` | read the polling level |
| `34 count active` + count x (X Y) | CPI levels |
| `11` | save to the mouse's memory |

Worked out by static analysis of the vendor's Windows software, for
interoperability. No vendor code or files are included. The tool does not touch
firmware. Use at your own risk.

## Tests

    python3 -m unittest

## Reports

Tried it on your mouse? Please open a
[device report](https://github.com/ovexro/rival3-linux/issues/new?template=device-report.md).
