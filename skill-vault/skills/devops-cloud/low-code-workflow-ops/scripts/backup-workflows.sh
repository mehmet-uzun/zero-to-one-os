#!/usr/bin/env bash
# Export every workflow of the instance to <dir>/<id>-<name>.json and write <dir>/index.tsv.
# Read-only against the instance. Requires: n8n-cli, jq, N8N_URL and N8N_API_KEY in the environment.
# Usage: backup-workflows.sh <output-dir>
set -euo pipefail
dir="${1:?usage: backup-workflows.sh <output-dir>}"
command -v n8n-cli >/dev/null || { echo "n8n-cli not found" >&2; exit 2; }
command -v jq >/dev/null || { echo "jq not found" >&2; exit 2; }
: "${N8N_URL:?set N8N_URL}"; : "${N8N_API_KEY:?set N8N_API_KEY}"
umask 077   # exports may contain pinned data or pasted secrets: keep them owner-only
mkdir -p "$dir"
list="$(n8n-cli workflow list --json --limit=250)"
total="$(printf '%s' "$list" | jq 'length')"
: > "$dir/index.tsv"
count=0
while IFS=$'\t' read -r id name; do
  safe="$(printf '%s' "$name" | tr -c 'A-Za-z0-9._-' '_' | cut -c1-60)"
  out="$dir/${id}-${safe}.json"
  n8n-cli workflow get "$id" --json > "$out"
  jq empty "$out"
  printf '%s\t%s\t%s\n' "$id" "$name" "$(basename "$out")" >> "$dir/index.tsv"
  count=$((count + 1))
done < <(printf '%s' "$list" | jq -r '.[] | [.id, .name] | @tsv')
echo "exported $count of $total workflows to $dir"
[ "$count" -eq "$total" ]
