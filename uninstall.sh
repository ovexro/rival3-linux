#!/bin/sh
set -eu
rm -rf "$HOME/.local/share/rival3"
rm -f "$HOME/.local/bin/rival3" "$HOME/.local/bin/rival3-gui" \
      "$HOME/.local/share/applications/rival3.desktop" \
      "$HOME/.local/share/icons/hicolor/scalable/apps/rival3.svg"
rm -rf "${XDG_CONFIG_HOME:-$HOME/.config}/rival3"
rm -f "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/rival3.desktop"
sudo rm -f /etc/udev/rules.d/60-rival3.rules
sudo udevadm control --reload-rules
echo "Removed."
