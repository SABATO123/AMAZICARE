#!/usr/bin/env bash
set -euo pipefail

mode="${1:---dry-run}"
if [[ "$mode" != "--dry-run" && "$mode" != "--apply" ]]; then
  printf 'Usage: %s [--dry-run|--apply]\n' "$0" >&2
  exit 2
fi

group="amazicare"
user="amazicare"
app_dir="/opt/amazicare"
log_dir="/var/log/amazicare"

if [[ "$mode" == "--dry-run" ]]; then
  printf 'DRY RUN on %s as %s\n' "$(hostname)" "$(id -un)"
  printf 'Would ensure system group %s and non-login system user %s\n' "$group" "$user"
  printf 'Would create %s and %s owned by %s:%s (0750)\n' "$app_dir" "$log_dir" "$user" "$group"
  printf 'Review this script, then explicitly run with sudo and --apply to make changes.\n'
  exit 0
fi

if [[ "$EUID" -ne 0 ]]; then
  printf 'ERROR: --apply requires root; no system changes made.\n' >&2
  exit 1
fi

getent group "$group" >/dev/null || groupadd --system "$group"
id "$user" >/dev/null 2>&1 || useradd --system --gid "$group" \
  --home-dir "$app_dir" --no-create-home --shell /usr/sbin/nologin "$user"
install -d -o "$user" -g "$group" -m 0750 "$app_dir" "$log_dir"
printf 'Provisioned %s (%s) and %s (%s) on %s\n' \
  "$user" "$(id -u "$user")" "$group" "$(getent group "$group" | cut -d: -f3)" "$(hostname)"
