#!/usr/bin/env bash
# One-time EC2 setup (Ubuntu 24.04). Idempotent, no secrets.   sudo bash scripts/ec2-setup.sh
# 1. formats + mounts the extra EBS volume at /mnt/exposit  2. moves Docker's data to it  3. installs Docker + compose
# 4. adds an 8 GB swapfile on it (Chatterbox + Blender in 8 GB).
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Run with sudo."; exit 1; }
MNT=/mnt/exposit
if ! mountpoint -q "$MNT"; then
  lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINT
  read -rp "Device of the EXTRA volume (e.g. /dev/nvme1n1): " DEV
  [ -b "$DEV" ] || { echo "$DEV is not a block device."; exit 1; }
  if [ -n "$(lsblk -no FSTYPE "$DEV" | head -1)" ] || lsblk -no MOUNTPOINT "$DEV" | grep -q .; then
    echo "$DEV already has a filesystem or is mounted: refusing to format it."; exit 1
  fi
  mkfs.ext4 -L exposit "$DEV"
  mkdir -p "$MNT"
  UUID="$(blkid -s UUID -o value "$DEV")"
  grep -q "$UUID" /etc/fstab || echo "UUID=$UUID $MNT ext4 defaults,nofail 0 2" >> /etc/fstab
  mount "$MNT"
fi
mkdir -p "$MNT"/{data,models,docker} "$MNT"/models/cache/pip
chown -R 1000:1000 "$MNT"/data "$MNT"/models           # the container user (uid 1000)

if ! command -v docker >/dev/null; then
  apt-get update && apt-get install -y ca-certificates curl gnupg
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" > /etc/apt/sources.list.d/docker.list
  apt-get update && apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi
mkdir -p /etc/docker
if ! grep -q "$MNT/docker" /etc/docker/daemon.json 2>/dev/null; then
  systemctl stop docker docker.socket 2>/dev/null || true
  printf '{ "data-root": "%s/docker" }\n' "$MNT" > /etc/docker/daemon.json
  [ -d /var/lib/docker ] && [ -z "$(ls -A "$MNT/docker")" ] && cp -a /var/lib/docker/. "$MNT/docker/" || true
  systemctl start docker
fi
usermod -aG docker "${SUDO_USER:-ubuntu}" || true

if [ ! -f "$MNT/swapfile" ]; then
  fallocate -l 8G "$MNT/swapfile" && chmod 600 "$MNT/swapfile" && mkswap "$MNT/swapfile"
  echo "$MNT/swapfile none swap sw,nofail 0 0" >> /etc/fstab
fi
swapon --show | grep -q "$MNT/swapfile" || swapon "$MNT/swapfile"
sysctl -w vm.swappiness=10 >/dev/null
grep -q '^vm.swappiness' /etc/sysctl.conf || echo 'vm.swappiness=10' >> /etc/sysctl.conf

echo; echo "Done. Log out and back in (docker group), then:"
echo "  - from the laptop: scripts/sync-to-ec2.ps1 copies .env"
echo "  - here: bash scripts/ec2-run.sh   (set EXPOSIT_IMAGE first to pull your pushed image)"
