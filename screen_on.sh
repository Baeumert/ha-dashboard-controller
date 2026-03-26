#!/bin/bash

# Script to turn off monitor display when called by crontab
  #export WAYLAND_DISPLAY=wayland-1
  #export XDG_RUNTIME_DIR=/run/user/1000
  #/usr/bin/wlr-randr --output HDMI-A-1 --on --transform 270

env WAYLAND_DISPLAY=wayland-0 wlr-randr --output HDMI-A-1 --on
