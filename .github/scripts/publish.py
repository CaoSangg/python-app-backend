"""Publish only the local image verified by the two Trivy gates."""

import base64
import hashlib
import json
import os
import re
import ssl
import subprocess
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener

HOST = "hub.54.156.15.26.nip.io"
NAME = "lab/song-management"
REPO = HOST + "/" + NAME
CA = ".github/certs/harbor-ca.crt"
TYPES = ", ".join(
    [
        "application/vnd.oci.image.index.v1+json",
        "application/vnd.oci.image.manifest.v1+json",
        "application/vnd.docker.distribution.manifest.list.v2+json",
        "application/vnd.docker.distribution.manifest.v2+json",
    ]
)
ABSENCE_CODES = frozenset({"MANIFEST_UNKNOWN", "NOT_FOUND", "NAME_UNKNOWN"})


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def check_head(sha):
    require(re.fullmatch("[0-9a-f]{40}", sha), "Invalid release SHA")
    command = ["git", "ls-remote", "--exit-code", "origin", "refs/heads/main"]
    result = subprocess.check_output(command, text=True).split()
    require(result == [sha, "refs/heads/main"], "Stale main SHA, release stopped")


def inspect_image(tag):
    obj = json.loads(subprocess.check_output(["docker", "image", "inspect", tag]))[0]
    digest = obj.get("Descriptor", {}).get("digest", "")
    require(re.fullmatch("sha256:[a-f0-9]{64}", digest), "Missing OCI descriptor")
    require(obj["Os"] == "linux" and obj["Architecture"] == "amd64", "Wrong platform")
    return digest


def registry_digest(opener, token, ref):
    url = f"https://{HOST}/v2/{NAME}/manifests/{ref}"
    request = Request(
        url, headers={"Authorization": "Bearer " + token, "Accept": TYPES}
    )
    try:
        response = opener.open(request, timeout=20)
    except HTTPError as error:
        if error.code != 404:
            raise SystemExit(
                f"Registry manifest check failed (http={error.code}), GitOps unchanged"
            ) from None
        try:
            payload = json.load(error)
        except ValueError:
            raise SystemExit(
                "Registry did not confirm tag absence (http=404, non-JSON body)"
            ) from None
        errors = payload.get("errors", []) if isinstance(payload, dict) else []
        is_absent = (
            isinstance(errors, list)
            and len(errors) == 1
            and isinstance(errors[0], dict)
            and errors[0].get("code") in ABSENCE_CODES
        )
        codes = (
            [e.get("code") for e in errors if isinstance(e, dict)]
            if isinstance(errors, list)
            else []
        )
        require(
            is_absent,
            f"Registry did not confirm tag absence (http=404, codes={codes})",
        )
        return None
    with response:
        require(response.status == 200, "Manifest unavailable")
        digest = "sha256:" + hashlib.sha256(response.read()).hexdigest()
        require(
            response.headers.get("Docker-Content-Digest") == digest, "Unverified digest"
        )
        return digest


def publish(opener, token, sha, local):
    tag = REPO + ":" + sha
    check_head(sha)
    require(inspect_image(tag) == local, "Local artifact changed after scanning")
    remote = registry_digest(opener, token, sha)
    if remote is None:
        # TV1 must enforce immutable SHA tags in Harbor before enabling release.
        check_head(sha)
        subprocess.run(["docker", "push", tag], check=True)
    else:
        require(remote == local, "SHA tag already exists with a different digest")
        print("Reusing verified immutable SHA tag")
    require(registry_digest(opener, token, sha) == local, "Tag verification failed")
    require(
        registry_digest(opener, token, local) == local, "Digest verification failed"
    )


def main():
    sha = os.environ["GITHUB_SHA"]
    local = os.environ["SCANNED_DIGEST"]
    user = os.environ.pop("HARBOR_PUSH_USER")
    password = os.environ.pop("HARBOR_PUSH_SECRET")
    require(user and password, "Missing Harbor robot credentials")
    ctx = ssl.create_default_context(cafile=CA)
    ctx.hostname_checks_common_name = False
    opener = build_opener(HTTPSHandler(context=ctx), NoRedirect())
    try:
        with opener.open(f"https://{HOST}/api/v2.0/health", timeout=15) as response:
            require(
                response.status == 200
                and json.load(response).get("status") == "healthy",
                "Harbor unhealthy, GitOps unchanged",
            )
    except Exception:
        sys.exit("Harbor unavailable or TLS verification failed, GitOps unchanged")

    auth = base64.b64encode(f"{user}:{password}".encode()).decode()
    query = urlencode(
        {"service": "harbor-registry", "scope": f"repository:{NAME}:pull,push"}
    )
    req = Request(
        f"https://{HOST}/service/token?{query}",
        headers={"Authorization": "Basic " + auth},
    )
    with opener.open(req, timeout=20) as response:
        token = json.load(response)["token"]
        require(isinstance(token, str) and token, "Missing registry token")
    try:
        subprocess.run(
            ["docker", "login", HOST, "--username", user, "--password-stdin"],
            input=(password + "\n").encode(),
            check=True,
            capture_output=True,
        )
        publish(opener, token, sha, local)
    finally:
        subprocess.run(["docker", "logout", HOST], check=True)
    with Path(os.environ["GITHUB_OUTPUT"]).open("a") as output:
        print("digest=" + local, file=output)
    print(REPO + "@" + local)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"Harbor release failed ({type(exc).__name__}), GitOps unchanged")
