#!/usr/bin/env bash
# Download one stock image from a GitHub release of this repository.
#
# usage: fetch_stock_asset.sh <release-tag|latest> <asset-name> <image-name-inside-zip> <dest>
#
# The release asset may be the raw image or a ZIP that contains exactly one file whose
# basename equals <image-name-inside-zip> (for example vendor_boot.img or boot.img).
# Needs GH_TOKEN and GITHUB_REPOSITORY (both present in GitHub Actions), gh, jq, unzip, file.
set -euo pipefail

tag="$1"; asset="$2"; member="$3"; dest="$4"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

if [ "$tag" = "latest" ]; then
  api="repos/$GITHUB_REPOSITORY/releases/latest"
else
  api="repos/$GITHUB_REPOSITORY/releases/tags/$tag"
fi
gh api "$api" > "$work/release.json"

url="$(jq -r --arg n "$asset" '.assets[]? | select(.name == $n) | .url' "$work/release.json" | head -n1)"
if [ -z "$url" ] || [ "$url" = "null" ]; then
  echo "::error::Asset '$asset' not found in release '$tag'. Available assets:"
  jq -r '.assets[]?.name' "$work/release.json"
  exit 1
fi

curl -fL -H "Accept: application/octet-stream" -H "Authorization: Bearer $GH_TOKEN" \
  "$url" -o "$work/asset"

if file "$work/asset" | grep -qi "zip archive"; then
  path="$(unzip -Z1 "$work/asset" | awk -F/ -v m="$member" '$NF == m { print; n++ } END { if (n != 1) exit 1 }')" || {
    echo "::error::ZIP '$asset' must contain exactly one '$member'. Contents:"
    unzip -Z1 "$work/asset"
    exit 1
  }
  unzip -p "$work/asset" "$path" > "$dest"
else
  cp "$work/asset" "$dest"
fi

test -s "$dest"
echo "Fetched $member from '$asset': $(stat -c%s "$dest") bytes"
