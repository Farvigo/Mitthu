#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
for file in install.sh uninstall.sh scripts/*.sh src/bin/*; do
  [[ -f "$file" ]] || continue
  if head -n 1 "$file" | grep -q 'bash'; then
    bash -n "$file"
  fi
done
