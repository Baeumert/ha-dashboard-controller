# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Home Assistant Magic Mirror kiosk dashboard system designed to run on a Raspberry Pi (or similar embedded Linux device) with a connected HDMI monitor. It displays a Home Assistant web dashboard in a full-screen Chromium browser.

## Running the Scripts

```bash
# Launch Chromium in kiosk mode showing the HA dashboard
./ha-dash.sh

# Turn on the HDMI monitor (Wayland)
./screen_on.sh

# Turn off the HDMI monitor (Wayland)
./screen_off.sh
```

## Architecture

- **Display system**: Wayland (uses `wlr-randr` to control the HDMI-A-1 output)
- **Browser**: Chromium in kiosk mode, no UI chrome, cache cleared on start
- **Dashboard URL**: Home Assistant instance at `https://homeassistant.baeumert.eu/magicmirror-dash/0`
- **Intended deployment**: Scripts called via cron or systemd to manage startup and monitor power scheduling

## Dependencies

- `chromium-browser` — for kiosk display
- `wlr-randr` — for Wayland monitor power control
- Wayland compositor running (e.g., `sway` or similar wlroots-based compositor)
