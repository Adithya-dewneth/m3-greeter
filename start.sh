#!/bin/sh
# Start the M3 greeter; fall back to Mint's greeter if it crashes.
/usr/bin/python3 /usr/share/m3-greeter/greeter.py && exit 0
echo "M3 greeter failed, starting slick-greeter" >&2
exec slick-greeter
