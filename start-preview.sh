#!/bin/sh
set -eu
cd "$(dirname "$0")"
if ! systemctl --user is-active --quiet vibe-dj-preview.service; then
  systemd-run --user --unit=vibe-dj-preview --working-directory="$PWD" /usr/bin/python3 "$PWD/preview.py"
fi
curl --retry 5 --retry-connrefused -fsS http://127.0.0.1:49321/songs >/dev/null
