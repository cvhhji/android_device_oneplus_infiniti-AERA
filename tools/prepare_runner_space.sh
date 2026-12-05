#!/bin/bash
set -euo pipefail

printf 'Runner storage before cleanup\n'
df -B1
lsblk -b -o NAME,SIZE,TYPE,MOUNTPOINTS
swapon --show
sudo du -x -B1 -d2 /opt /usr/local /usr/share /home/runner /mnt 2>/dev/null | sort -n | tail -n 45 || true

sudo rm -rf \
  /usr/local/lib/android \
  /usr/share/dotnet \
  /opt/ghc \
  /usr/local/share/boost \
  /usr/share/swift \
  /usr/local/.ghcup \
  /opt/hostedtoolcache \
  /opt/az \
  /usr/local/share/powershell \
  /usr/local/share/chromium \
  /opt/google/chrome \
  /opt/microsoft/msedge \
  /usr/local/lib/node_modules

if command -v docker >/dev/null 2>&1; then
  sudo docker image prune -af | tail -n 1 || true
fi
sudo apt-get clean
printf 'Runner storage after cleanup\n'
df -B1
