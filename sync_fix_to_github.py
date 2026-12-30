#!/usr/bin/env python3
"""Incrementally update changed files on GitHub via REST Git Data API."""
import base64
import json
import os
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
TOKEN = os.environ.get("GH_TOKEN", "")
OWNER, REPO, BRANCH = "ilanlande", "my-ltx-hub", "main"
API = "https://api.github.com"
DELETE = ["package.json", "SETUP.md"]
UPDATE = ["README.md", "package.json.example"]


def api(method, path, data=None):
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(API + path, data=body, method=method)
    req.add_header("Authorization", "Bearer " + TOKEN)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "my-ltx-hub-push")
    if body:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return json.loads(raw.decode("utf-8")) if raw else {}
    except urllib.error.HTTPError as e:
        raise RuntimeError("%s %s -> %s: %s" % (method, path, e.code, e.read().decode("utf-8", "ignore")[:300])) from e


ref = api("GET", "/repos/%s/%s/git/ref/heads/%s" % (OWNER, REPO, BRANCH))
base_sha = ref["object"]["sha"]
base_tree = api("GET", "/repos/%s/%s/git/commits/%s" % (OWNER, REPO, base_sha))["tree"]["sha"]
entries = []
for rel in DELETE:
    pass  # GitHub tree API deletes omitted paths when base_tree is provided
for rel in UPDATE:
    content = open(os.path.join(ROOT, rel), "rb").read()
    sha = api("POST", "/repos/%s/%s/git/blobs" % (OWNER, REPO), {
        "content": base64.b64encode(content).decode("ascii"), "encoding": "base64"
    })["sha"]
    entries.append({"path": rel, "mode": "100644", "type": "blob", "sha": sha})

tree = api("POST", "/repos/%s/%s/git/trees" % (OWNER, REPO),
           {"base_tree": base_tree, "tree": entries})["sha"]
commit = api("POST", "/repos/%s/%s/git/commits" % (OWNER, REPO), {
    "message": "fix: drop package.json so Cloudflare Pages builds as pure static site",
    "tree": tree, "parents": [base_sha],
    "author": {"name": "lanlande", "email": "lanlande@users.noreply.github.com"},
    "committer": {"name": "lanlande", "email": "lanlande@users.noreply.github.com"},
})["sha"]
api("PATCH", "/repos/%s/%s/git/refs/heads/%s" % (OWNER, REPO, BRANCH), {"sha": commit})
print("FIX PUSHED", commit[:12])
