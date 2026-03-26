#!/bin/bash

export WAYLAND_DISPLAY=wayland-0
export XDG_RUNTIME_DIR=/run/user/1000

/usr/bin/chromium-browser 'https://homeassistant.baeumert.eu/magicmirror-dash/0?kiosk' \
  --ozone-platform=wayland \
  --disable-gpu-sandbox \
  --kiosk --noerrdialogs --disable-infobars \
  --no-first-run --start-maximized --hide-scrollbars \
  --user-data-dir=/home/ronny/.config/chromium-kiosk \
  --password-store=basic \
  --force-dark-mode --enable-features=WebContentsForceDark
