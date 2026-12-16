#!/usr/bin/env bash
set -euo pipefail
dest="$RUNNER_TEMP/song-tools"
mkdir -p "$dest"
echo "$dest" >> "$GITHUB_PATH"

install_pinned() {
  local name="$1" url="$2" sha="$3" archive="$RUNNER_TEMP/$1.tar.gz"
  curl --fail --silent --show-error --location --proto '=https' --retry 3 "$url" -o "$archive"
  echo "$sha  $archive" | sha256sum --check -
  tar -xzf "$archive" -C "$dest" "$name"
  test -x "$dest/$name"
}

case "$1" in
  trivy)
    install_pinned trivy \
      https://github.com/aquasecurity/trivy/releases/download/v0.77.0/trivy_0.77.0_Linux-64bit.tar.gz \
      c9504e6ff8184b91e8e7266c84ad8538f76347f1e5488e07cb083855883cd9a6
    ;;
  gitops)
    install_pinned kustomize \
      https://github.com/kubernetes-sigs/kustomize/releases/download/kustomize%2Fv5.8.3/kustomize_v5.8.3_linux_amd64.tar.gz \
      cb9e31198d3f63b44848bd0afc4c8efc56e6cfef9c93a4a39a211940e6decd61
    install_pinned kubeconform \
      https://github.com/yannh/kubeconform/releases/download/v0.8.0/kubeconform-linux-amd64.tar.gz \
      9bc2bffbf71f261128533edaf912153948b7ff238f9a531ae6d34466ec287883
    ;;
  *) exit 1 ;;
esac
