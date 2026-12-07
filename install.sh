#!/bin/sh
# Installs for the current user; only the udev rule needs sudo.
set -eu
cd "$(dirname "$0")"
if [ "$(id -u)" -eq 0 ]; then
    echo "Run without sudo: ./install.sh (it asks for the password itself)." >&2
    exit 1
fi
command -v python3 >/dev/null || { echo "python3 is required." >&2; exit 1; }
lib="$HOME/.local/share/rival3"
bin="$HOME/.local/bin"
mkdir -p "$lib" "$bin" "$HOME/.local/share/applications"
rm -rf "$lib/rival3"  # no leftovers from an older version
cp -r rival3 "$lib/"
for pair in rival3:cli rival3-gui:gui; do
    printf '#!/bin/sh\nPYTHONPATH="%s" exec python3 -m rival3.%s "$@"\n' "$lib" "${pair#*:}" > "$bin/${pair%:*}"
    chmod +x "$bin/${pair%:*}"
done
sed "s|^Exec=.*|Exec=\"$bin/rival3-gui\"|" data/rival3.desktop > "$HOME/.local/share/applications/rival3.desktop"
icons="$HOME/.local/share/icons/hicolor/scalable/apps"
mkdir -p "$icons"
cp data/rival3.svg "$icons/"
sudo install -m 644 udev/60-rival3.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
sudo udevadm trigger --subsystem-match=hidraw
echo "Done. Open 'Rival 3' from the application menu, or run: $bin/rival3 off"
if ! python3 -c 'import gi; gi.require_version("Gtk", "3.0")' 2>/dev/null; then
    echo "The window also needs GTK 3 bindings (Debian/Ubuntu/Mint:"
    echo "sudo apt install python3-gi gir1.2-gtk-3.0). The command line works without them."
fi
