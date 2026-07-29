#!/usr/bin/env bash
set -euo pipefail

TARGET_USER="${1:-${SUDO_USER:-${USER}}}"

if ! getent group docker >/dev/null; then
  sudo groupadd docker
fi

sudo usermod -aG docker "${TARGET_USER}"

echo "Added ${TARGET_USER} to docker group."
echo "Log out and log back in, or run:"
echo "  newgrp docker"
echo "Then verify with:"
echo "  docker ps"
