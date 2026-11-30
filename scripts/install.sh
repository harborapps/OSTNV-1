#!/usr/bin/env bash
# OSTNV-1 installer for Raspberry Pi OS Lite (Bookworm or newer) on a Pi Zero 2 W.
# Run from the repo root:   sudo ./scripts/install.sh
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
  echo "run with sudo: sudo ./scripts/install.sh" >&2
  exit 1
fi

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
INSTALL_DIR=/opt/ostnv

echo "==> installing packages"
apt-get update
apt-get install -y python3-opencv python3-numpy python3-gpiozero v4l-utils

echo "==> copying app to $INSTALL_DIR"
rm -rf "$INSTALL_DIR"
mkdir -p "$INSTALL_DIR"
cp -r "$REPO_DIR/ostnv" "$INSTALL_DIR/"

echo "==> installing systemd service"
cp "$REPO_DIR/systemd/ostnv.service" /etc/systemd/system/ostnv.service
systemctl daemon-reload
systemctl enable ostnv.service

# Hide the text console and blinking cursor behind the viewer.
CMDLINE=/boot/firmware/cmdline.txt
[[ -f $CMDLINE ]] || CMDLINE=/boot/cmdline.txt
if ! grep -q "vt.global_cursor_default=0" "$CMDLINE"; then
  echo "==> hiding console cursor ($CMDLINE)"
  sed -i '1 s/$/ consoleblank=0 vt.global_cursor_default=0 logo.nologo/' "$CMDLINE"
fi

echo
echo "Done. Plug in the TC001 and reboot:  sudo reboot"
echo "Check the camera with:               v4l2-ctl --list-devices"
echo "Logs:                                journalctl -u ostnv -f"
