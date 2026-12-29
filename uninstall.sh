#!/bin/sh
[ "$(id -u)" = 0 ] || { echo "Run: sudo sh uninstall.sh"; exit 1; }
cd "$(dirname "$0")"
[ -e /usr/share/m3-greeter ] && sh uninstall-lightdm.sh
rm -rf /usr/share/sddm/themes/m3 /etc/sddm.conf.d/99-m3.conf
rm -f /etc/dconf/db/gdm.d/99-m3
[ -e /etc/dconf/profile/.m3-made-gdm ] && rm -f /etc/dconf/profile/gdm /etc/dconf/profile/.m3-made-gdm
command -v dconf >/dev/null && dconf update
echo "Removed. Reboot."
