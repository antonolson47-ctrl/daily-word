#!/usr/bin/env bash
# Upload Daily Word art/ and maps/ to Cloudflare R2 (bucket dailyword-media, served at https://media.dailywordptl.com).
# Run this after adding new Saint Treatment images or maps to static/art or static/maps, BEFORE pushing the page.
#
# Credentials come only from environment variables (never stored on disk):
#   R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY   (R2 API token with Object Read & Write on dailyword-media)
# Optional: R2_BUCKET (default dailyword-media)
#
# Usage: scripts/sync_media_r2.sh [--dry-run]
set -euo pipefail

: "${R2_ACCESS_KEY_ID:?R2_ACCESS_KEY_ID is not set}"
: "${R2_SECRET_ACCESS_KEY:?R2_SECRET_ACCESS_KEY is not set}"

export RCLONE_CONFIG_R2_TYPE=s3
export RCLONE_CONFIG_R2_PROVIDER=Cloudflare
export RCLONE_CONFIG_R2_ACCESS_KEY_ID="$R2_ACCESS_KEY_ID"
export RCLONE_CONFIG_R2_SECRET_ACCESS_KEY="$R2_SECRET_ACCESS_KEY"
export RCLONE_CONFIG_R2_ENDPOINT="https://d572ea223635f2aca0adfd703dbbf54c.r2.cloudflarestorage.com"
export RCLONE_CONFIG_R2_ACL=private
export RCLONE_CONFIG_R2_NO_CHECK_BUCKET=true

BUCKET="${R2_BUCKET:-dailyword-media}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RCLONE="$(command -v rclone || echo "$HOME/.local/bin/rclone")"
DRY=()
if [[ "${1:-}" == "--dry-run" ]]; then DRY=(--dry-run); echo "Dry run: nothing will be uploaded."; fi

for d in art maps; do
  echo "== syncing static/$d -> r2:$BUCKET/$d"
  "$RCLONE" copy "$ROOT/static/$d" "r2:$BUCKET/$d" \
    --header-upload "Cache-Control: public, max-age=31536000, immutable" \
    --transfers 32 --checkers 32 --fast-list --stats-one-line "${DRY[@]}"
done

if [[ ${#DRY[@]} -eq 0 ]]; then
  for d in art maps; do
    echo "== r2:$BUCKET/$d"; "$RCLONE" size "r2:$BUCKET/$d" --fast-list
    echo "== check static/$d vs r2:$BUCKET/$d"; "$RCLONE" check "$ROOT/static/$d" "r2:$BUCKET/$d" --size-only --one-way --fast-list
  done
fi
echo "Done."
