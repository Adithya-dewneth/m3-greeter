#!/bin/sh
set -e
[ "$(id -u)" = 0 ] || { echo "Run: sudo sh install.sh"; exit 1; }
cd "$(dirname "$0")"
apt-get install -y python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-lightdm-1 librsvg2-common adwaita-icon-theme x11-xserver-utils pulseaudio-utils fonts-roboto
/usr/bin/python3 -c 'import gi; gi.require_version("LightDM","1"); from gi.repository import LightDM'
install -Dm755 greeter.py /usr/share/m3-greeter/greeter.py
install -Dm755 settings.py /usr/share/m3-greeter/settings.py
install -Dm644 other.py /usr/share/m3-greeter/other.py
mkdir -p /usr/share/m3-greeter/wallpapers && cp wallpapers/*.png /usr/share/m3-greeter/wallpapers/
install -Dm644 icons/m3-greeter.png /usr/share/icons/hicolor/256x256/apps/m3-greeter.png
ln -sf /usr/share/m3-greeter/settings.py /usr/local/bin/m3-greeter-settings
mkdir -p /usr/share/xgreeters /etc/lightdm/lightdm.conf.d /etc/guest-session/skel/.config/autostart
printf '[Desktop Entry]\nName=M3 Greeter\nExec=/usr/share/m3-greeter/start.sh\nType=Application\n' > /usr/share/xgreeters/m3-greeter.desktop
printf '[Desktop Entry]\nName=Login screen settings\nExec=m3-greeter-settings\nIcon=m3-greeter\nType=Application\nCategories=Settings;\n' > /usr/share/applications/m3-greeter-settings.desktop
printf '[Desktop Entry]\nType=Application\nName=Guest browser\nExec=firefox\n' > /etc/guest-session/skel/.config/autostart/m3-guest-browser.desktop
printf '[Seat:*]\ngreeter-session=m3-greeter\nallow-guest=true\n' > /etc/lightdm/lightdm.conf.d/99-m3-greeter.conf
install -Dm755 start.sh /usr/share/m3-greeter/start.sh
# Settings in lightdm.conf override ours, so disable other greeter-session lines there
[ -f /etc/lightdm/lightdm.conf ] && sed -i 's/^[[:space:]]*greeter-session[[:space:]]*=/#m3# &/' /etc/lightdm/lightdm.conf
if ! lightdm --show-config 2>&1 | grep -q 'greeter-session=m3-greeter'; then
    echo "ERROR: LightDM is still not set to use M3. Run: sudo sh diagnose.sh"; exit 1
fi
echo "Installed. Preview: python3 /usr/share/m3-greeter/greeter.py --test   Then reboot."
