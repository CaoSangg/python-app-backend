#!/usr/bin/env bash
set -euo pipefail
umask 077
test -n "$GITOPS_SSH_PRIVATE_KEY"
work=$(mktemp -d "$RUNNER_TEMP/song-gitops.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
printf '%s\n' "$GITOPS_SSH_PRIVATE_KEY" | tr -d '\r' > "$work/key"
unset GITOPS_SSH_PRIVATE_KEY
export GIT_SSH_COMMAND="ssh -F /dev/null -i $work/key -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=yes -o HostKeyAlgorithms=ssh-ed25519 -o UserKnownHostsFile=$GITHUB_WORKSPACE/.github/certs/github_known_hosts -o GlobalKnownHostsFile=/dev/null"
repo="$work/repo"
overlay=apps/song-api/overlays/prod
file="$overlay/kustomization.yaml"
git clone --single-branch --branch main git@github.com:CaoSangg/k3s-gitops-manifests.git "$repo"
initial=$(git -C "$repo" rev-parse HEAD)
(
  cd "$repo/$overlay"
  kustomize edit set image "song-api=$IMAGE_REPO@$REPO_DIGEST"
)
python3 .github/scripts/release-metadata.py "$repo/$file"
for stage in dev prod; do
  kustomize build "$repo/apps/song-api/overlays/$stage" > "$work/$stage.yaml"
  kubeconform -strict -summary -kubernetes-version 1.35.10 \
    -schema-location "$GITHUB_WORKSPACE/.github/schemas/{{.ResourceKind}}{{.KindSuffix}}.json" \
    -schema-location default "$work/$stage.yaml"
done
python3 .github/scripts/release-metadata.py --verify "$work/prod.yaml"
git -C "$repo" diff --check
git -C "$repo" add -- "$file"
if git -C "$repo" diff --cached --quiet; then
  echo "No GitOps change required"
  exit 0
fi
git -C "$repo" -c 'user.name=github-actions[bot]' \
  -c 'user.email=41898282+github-actions[bot]@users.noreply.github.com' \
  commit -m "release(song-api): $GITHUB_SHA" -- "$file"
git -C "$repo" fetch origin main
test "$(git -C "$repo" rev-parse origin/main)" = "$initial" || {
  echo "GitOps main changed, rerun after review"
  exit 1
}
git -C "$repo" merge-base --is-ancestor origin/main HEAD
bash .github/scripts/check-main.sh
git -C "$repo" push origin HEAD:refs/heads/main
