#!/usr/bin/env bash
set -euo pipefail

bin="$HOME/.local/lib/mitthu/bin"
data="${XDG_DATA_HOME:-$HOME/.local/share}"
config="${XDG_CONFIG_HOME:-$HOME/.config}"
stop_services=1

while [[ $# -gt 0 ]]; do
  case "$1" in
    --no-stop)
      stop_services=0
      ;;
    -h|--help)
      printf 'Usage: %s [--no-stop]\n' "${0##*/}"
      printf 'Removes Mitthu scripts, user systemd units, desktop entry, and icons.\n'
      printf 'Preserves %s/mitthu (settings, keys, vocabulary) and %s/mitthu (models/history).\n' "$config" "$data"
      exit 0
      ;;
    *)
      printf 'Unknown option: %s\nUsage: %s [--no-stop]\n' "$1" "${0##*/}" >&2
      exit 2
      ;;
  esac
  shift
done

units=(
  mitthu-key.service
  mitthu-pill.service
  mitthu-tray.service
  mitthu-rode.service
  mitthu-whisper.service
  mitthu-focusd.service
)

if [[ $stop_services -eq 1 ]] && command -v systemctl >/dev/null 2>&1; then
  for unit in "${units[@]}"; do
    systemctl --user disable --now "$unit" >/dev/null 2>&1 || true
  done
fi

if [[ -d "$bin" ]]; then
  for file in \
    dictate dictate-engine dictate-key dictate-learn dictate-monitor \
    dictate-pill dictate-rode dictate-settings dictate-tray dictate-vocab \
    dictate_common.py dictate_media.py dictate_metrics.py mitthu-focus.py mitthu-whisper \
    mitthu_features.py rode-dictate; do
    rm -f "$bin/$file"
  done
  rm -rf "$bin/__pycache__"
  rmdir "$bin" 2>/dev/null || true
  rmdir "$HOME/.local/lib/mitthu" 2>/dev/null || true
fi

for unit in "${units[@]}"; do
  rm -f "$config/systemd/user/$unit"
done

rm -f "$data/applications/mitthu.desktop"

for size in 16 24 32 48 64 128 256 512; do
  rm -f "$data/icons/hicolor/${size}x${size}/apps/mitthu.png"
done

if [[ $stop_services -eq 1 ]] && command -v systemctl >/dev/null 2>&1; then
  systemctl --user daemon-reload >/dev/null 2>&1 || true
fi

printf 'Mitthu uninstalled. User settings (%s/mitthu) and local data/models (%s/mitthu) were preserved.\n' "$config" "$data"
