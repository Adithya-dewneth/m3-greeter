#!/bin/sh
[ "$(id -u)" = 0 ] || { echo "Run: sudo sh uninstall.sh"; exit 1; }
[ -f /etc/lightdm/lightdm.conf ] && sed -i 's/^#m3# //' /etc/lightdm/lightdm.conf
rm -f /etc/lightdm/lightdm.conf.d/99-m3-greeter.conf /usr/share/xgreeters/m3-greeter.desktop /usr/share/applications/m3-greeter-settings.desktop /usr/local/bin/m3-greeter-settings /etc/guest-session/skel/.config/autostart/m3-guest-browser.desktop
rm -rf /usr/share/m3-greeter /usr/share/icons/hicolor/256x256/apps/m3-greeter.png
echo "Removed. Reboot to get the old login screen back."
