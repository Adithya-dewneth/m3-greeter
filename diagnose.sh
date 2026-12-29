#!/bin/sh
# Usage: sudo sh diagnose.sh > report.txt
echo "== system"; grep PRETTY /etc/os-release; cat /etc/X11/default-display-manager
echo "== active settings"; lightdm --show-config 2>&1
echo "== files"; ls -l /usr/share/m3-greeter /usr/share/xgreeters
echo "== greeter log"; tail -n 40 /var/log/lightdm/seat0-greeter.log
echo "== lightdm log"; grep -iE "greeter|error|fail" /var/log/lightdm/lightdm.log | tail -n 30
