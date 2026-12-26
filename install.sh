#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
bin="$HOME/.local/lib/mitthu/bin"
data="${XDG_DATA_HOME:-$HOME/.local/share}"
config="${XDG_CONFIG_HOME:-$HOME/.config}"
# Refuse to replace existing files. Installation never starts services.
for target in "$bin" "$data/applications/mitthu.desktop" "$config/systemd/user/mitthu-key.service" "$config/systemd/user/mitthu-pill.service" "$config/systemd/user/mitthu-tray.service" "$config/systemd/user/mitthu-rode.service" "$config/systemd/user/mitthu-whisper.service"; do
  if [[ -e "$target" || -L "$target" ]]; then
    printf 'Already exists, stopping: %s\n' "$target" >&2
    exit 1
  fi
done
for size in 16 24 32 48 64 128 256 512; do
  target="$data/icons/hicolor/${size}x${size}/apps/mitthu.png"
  if [[ -e "$target" || -L "$target" ]]; then
    printf 'Already exists, stopping: %s\n' "$target" >&2
    exit 1
  fi
done
install -d "$bin" "$data/applications" "$config/systemd/user"
for source in "$root"/src/bin/*; do
  if [[ "${source##*/}" == *.py ]]; then
    install -m 644 "$source" "$bin/"
  else
    install -m 755 "$source" "$bin/"
  fi
done
for source in "$root"/services/*.service; do
  install -m 644 "$source" "$config/systemd/user/"
done
for size in 16 24 32 48 64 128 256 512; do
  install -Dm 644 "$root/assets/icons/${size}x${size}.png" "$data/icons/hicolor/${size}x${size}/apps/mitthu.png"
done
escaped=$(printf '%s' "$bin" | sed 's/[&|\\]/\\&/g')
sed "s|@BIN_DIR@|$escaped|g" "$root/mitthu.desktop" > "$data/applications/mitthu.desktop"
printf 'Mitthu files installed. Review README.md before enabling services.\n'
