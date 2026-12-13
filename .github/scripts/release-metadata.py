"""Update the release annotation and verify the rendered production workload."""

import os
import re
import sys
from pathlib import Path

import yaml


def require(ok, message):
    if not ok:
        raise SystemExit(message)


sha = os.environ["GITHUB_SHA"]
digest = os.environ["REPO_DIGEST"]
image = os.environ["IMAGE_REPO"] + "@" + digest
key = "song-management.dev/source-sha"
require(re.fullmatch("[a-f0-9]{40}", sha), "Invalid SHA")
require(re.fullmatch("sha256:[a-f0-9]{64}", digest), "Invalid digest")
path = Path(sys.argv[-1])
content = path.read_text(encoding="utf-8")
if sys.argv[1] == "--verify":
    objects = list(yaml.safe_load_all(content))
    for kind, name in [("Deployment", "song-api"), ("Job", "song-migrate")]:
        matches = [
            d for d in objects if d["kind"] == kind and d["metadata"]["name"] == name
        ]
        require(len(matches) == 1, "Missing or duplicate " + kind)
        obj = matches[0]
        require(
            obj["metadata"]["namespace"] == "song-management", "Unexpected namespace"
        )
        require(obj["metadata"]["annotations"][key] == sha, "Wrong source SHA")
        containers = obj["spec"]["template"]["spec"]["containers"]
        require(
            len(containers) == 1 and containers[0]["image"] == image, "Image mismatch"
        )
else:
    pattern = rf"""(?m)^([ ]+{re.escape(key)}:)[ ]+['"]?[0-9a-f]{{40}}['"]?[ ]*$"""
    updated, count = re.subn(pattern, rf'\1 "{sha}"', content)
    require(count == 1, "Expected a single source SHA annotation")
    path.write_text(updated, encoding="utf-8")
