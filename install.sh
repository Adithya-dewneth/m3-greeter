#!/bin/sh
# Usage: sudo sh install.sh [lightdm|sddm|gdm]
set -e
[ "$(id -u)" = 0 ] || { echo "Run: sudo sh install.sh"; exit 1; }
cd "$(dirname "$0")"
dm="$1"
[ -n "$dm" ] || dm=$(basename "$(cat /etc/X11/default-display-manager 2>/dev/null)")
[ -n "$dm" ] || dm=$(basename "$(readlink -f /etc/systemd/system/display-manager.service)" .service)
echo "Login manager: $dm"
case "$dm" in
lightdm) sh install-lightdm.sh ;;
sddm)
    command -v apt-get >/dev/null && apt-get install -y qml-module-qtquick2 qml-module-qtquick-window2 || true
    mkdir -p /usr/share/sddm/themes/m3 /etc/sddm.conf.d
    cp sddm/* /usr/share/sddm/themes/m3/
    command -v sddm-greeter-qt6 >/dev/null && sed -i 's/QtVersion=5/QtVersion=6/' /usr/share/sddm/themes/m3/metadata.desktop
    printf '[Theme]\nCurrent=m3\n' > /etc/sddm.conf.d/99-m3.conf
    if grep -q '^Current=' /etc/sddm.conf 2>/dev/null; then echo "WARNING: /etc/sddm.conf sets another theme. Remove its Current= line."; fi
    echo "Preview: sddm-greeter --test-mode --theme /usr/share/sddm/themes/m3  (Qt6: sddm-greeter-qt6)" ;;
gdm|gdm3)
    mkdir -p /etc/dconf/db/gdm.d /etc/dconf/profile
    if [ ! -e /etc/dconf/profile/gdm ]; then
        { echo user-db:user; echo system-db:gdm
          [ -f /usr/share/gdm/greeter-dconf-defaults ] && echo file-db:/usr/share/gdm/greeter-dconf-defaults
        } > /etc/dconf/profile/gdm
        touch /etc/dconf/profile/.m3-made-gdm
    fi
    printf "[org/gnome/desktop/interface]\ncolor-scheme='prefer-dark'\nclock-show-weekday=true\n\n[org/gnome/login-screen]\nbanner-message-enable=true\nbanner-message-text='Fun fact: octopuses have three hearts.'\n" > /etc/dconf/db/gdm.d/99-m3
    dconf update
    echo "GDM: applied dark mode, weekday and a message. GDM keeps its own layout." ;;
*) echo "Unsupported login manager: '$dm'. Nothing was changed."; exit 1 ;;
esac
echo "Done. Reboot to see it."
