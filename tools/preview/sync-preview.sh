#!/usr/bin/env bash
# Download only successful, immutable main-branch build artifacts.
set -euo pipefail
umask 022
repo=khthorse/TerjeModsWiki
root="${TERJE_PREVIEW_ROOT:-$HOME/docker/terjemods-preview}"
mkdir -p "$root/releases"
exec 9>"$root/.sync.lock"
flock -w 300 9 || { echo "Preview sync lock timed out"; exit 1; }

run=$(gh api "repos/$repo/actions/workflows/deploy.yml/runs?branch=main&status=success&per_page=30" \
  --jq '.workflow_runs | map(select(
    .head_repository.full_name == "khthorse/TerjeModsWiki" and .head_branch == "main" and
    (.event == "push" or .event == "workflow_dispatch"))) | first | .id // empty')
[[ "$run" =~ ^[0-9]+$ ]] || { echo "No successful main build available"; exit 1; }
sha=$(gh api "repos/$repo/actions/runs/$run" --jq '.head_sha')
[[ "$sha" =~ ^([0-9a-f]{40}|[0-9a-f]{64})$ ]] || exit 1
# A stale API result (e.g. during a rerun) must never roll back current.
if [[ -L "$root/current" ]]; then
  current=$(readlink "$root/current")
  [[ "$current" =~ ^releases/([0-9]+)-[0-9a-f]+$ ]] || exit 1
  if (( run < BASH_REMATCH[1] )); then
    echo "Refusing older preview run $run"
    exit 1
  fi
fi
name="$run-$sha"
target="$root/releases/$name"
if [[ -L "$root/current" && "$(readlink "$root/current")" == "releases/$name" ]]; then
  echo "Preview already current: $sha"
  exit 0
fi

stage=$(mktemp -d "$root/releases/.download.XXXXXXXX")
link="$root/.current.$$.tmp"
trap 'rm -rf -- "$stage"; rm -f -- "$link"' EXIT
gh run download "$run" --repo "$repo" --name terjemods-preview --dir "$stage"
test -s "$stage/index.html"
test -s "$stage/website/app.mjs"
jq -e --arg sha "$sha" '.edition == "development" and .commit == $sha' "$stage/preview-info.json" >/dev/null
grep -Fq 'DEVELOPMENT BUILD' "$stage/index.html"
grep -Fq 'export const edition = "development";' "$stage/website/site-edition.mjs"
# No files from the build are executed. Only serve static assets.
if [[ -e "$target" ]]; then
  echo "Existing release directory: $target; refusing to overwrite"
  exit 1
fi
chmod 755 "$stage"
mv -- "$stage" "$target"
ln -s "releases/$name" "$link"
mv -Tf -- "$link" "$root/current"
echo "Preview now serves $sha (run $run)"
