#!/usr/bin/env bash
# verify_live.sh <base-url> <expected-revision>
#
# Proves a deploy is live: polls <base-url>${VERSION_PATH} until the response
# contains <expected-revision> AND <base-url>${HEALTH_PATH} returns HTTP 200.
# "The deploy command exited 0" is not evidence; this is.
#
# Environment (optional):
#   VERSION_PATH  default /version
#   HEALTH_PATH   default /health/ready
#   VERIFY_TRIES  default 12
#   VERIFY_SLEEP  seconds between tries, default 5   (12 x 5 = 60 s budget)
# Exit: 0 live and healthy, 1 not live, 2 usage error.
set -euo pipefail

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'
  exit 0
fi
if [[ $# -ne 2 ]]; then
  echo "usage: $0 <base-url> <expected-revision>" >&2
  exit 2
fi
base="${1%/}"
want="$2"
version_path="${VERSION_PATH:-/version}"
health_path="${HEALTH_PATH:-/health/ready}"
tries="${VERIFY_TRIES:-12}"
pause="${VERIFY_SLEEP:-5}"

for ((i = 1; i <= tries; i++)); do
  got="$(curl -fsS --max-time 5 "${base}${version_path}" 2>/dev/null || true)"
  code="$(curl -s -o /dev/null --max-time 5 -w '%{http_code}' "${base}${health_path}" 2>/dev/null || true)"
  if [[ -n "$got" && "$got" == *"$want"* && "$code" == "200" ]]; then
    echo "LIVE: revision ${want} serving and healthy (attempt ${i}/${tries})"
    exit 0
  fi
  echo "attempt ${i}/${tries}: version='${got:0:80}' health=${code:-none}"
  if (( i < tries )); then sleep "$pause"; fi
done
echo "NOT LIVE: ${base} does not serve ${want} with a healthy ${health_path} after $((tries * pause))s" >&2
exit 1
