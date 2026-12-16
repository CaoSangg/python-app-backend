#!/usr/bin/env bash
set -euo pipefail
test "$GITHUB_REF" = refs/heads/main
test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
remote=$(git ls-remote --exit-code origin refs/heads/main)
if [[ "$remote" != "$GITHUB_SHA"$'\t'refs/heads/main ]]; then
  echo "Stale main SHA, refusing release"
  exit 1
fi
