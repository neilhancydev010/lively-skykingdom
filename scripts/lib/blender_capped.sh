#!/usr/bin/env bash
# Blender with a hard memory limit, so a fault can never take the desktop down with it. Usage: blender_capped.sh ARGS...   (SKY_MEM=7G to change)
exec systemd-run --user --scope --quiet -p MemoryMax="${SKY_MEM:-8G}" -p MemorySwapMax=512M blender "$@"
