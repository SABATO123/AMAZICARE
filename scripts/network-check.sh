#!/usr/bin/env bash
set -euo pipefail

url="${1:-http://127.0.0.1:8080/api/health}"
host="$(hostname)"
user="$(id -un)"

printf 'AmaziCare network verification | user=%s host=%s\n' "$user" "$host"
printf 'Addresses:\n'
ip -brief address
printf '\nListening TCP ports:\n'
ss -lnt
printf '\nHTTP check: %s\n' "$url"
if ! response="$(curl --silent --show-error --fail --max-time 5 "$url")"; then
  printf 'ERROR: endpoint is unreachable or returned a non-success status.\n' >&2
  exit 1
fi
printf 'HTTP response: %s\n' "$response"
