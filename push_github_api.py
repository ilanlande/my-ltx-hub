#!/usr/bin/env python3
"""Push local my-ltx-hub repo to GitHub using the REST Git Data API (no git:// HTTPS needed).

Usage:
    $env:GH_TOKEN='ghp_...'
    python push_github_api.py
"""
import base64
import fnmatch
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
TOKEN = os.environ.get("GH_TOKEN", "")
OWNER = "ilanlande"
REPO = "my-ltx-hub"
BRANCH = "main"
API = "https://api.github.com"


def api(method, path, data=None):
    url = API + path
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("Authorization", "Bearer " + TOKEN)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "my-ltx-hub-push")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    if body:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return json.loads(raw.decode("utf-8")) if raw else {}
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "ignore")[:500]
        raise RuntimeError("%s %s -> HTTP %s: %s" % (method, path, e.code, detail)) from e


def ignored(rel):
    if rel.startswith(".git/"):
        return True
    pats = open(os.path.join(ROOT, ".gitignore"), encoding="utf-8").read().splitlines()
    for p in pats:
        p = p.strip()
        if not p or p.startswith("#"):
            continue
        if p.endswith("/"):
            if rel.startswith(p):
                return True
        elif fnmatch.fnmatch(rel, p) or fnmatch.fnmatch(os.path.basename(rel), p):
            return True
    return False


def main():
    if not TOKEN:
        raise SystemExit("set GH_TOKEN first")

    # 1. gather local files from git index (authoritative staged tree)
    out = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    files = [x.decode("utf-8") for x in out.split(b"\0") if x]
    files = [f for f in files if not ignored(f)]
    print("local files:", len(files), flush=True)

    # 2. ensure repo exists
    try:
        api("GET", "/repos/%s/%s" % (OWNER, REPO))
    except RuntimeError as e:
        if "404" in str(e):
            api("POST", "/user/repos", {"name": REPO, "private": False, "auto_init": False})
            print("created repo", OWNER + "/" + REPO, flush=True)
        else:
            raise

    # 3. seed the empty repository with an initial file via Contents API,
    #    because Git Data API refuses blobs on an empty repo (409 Git Repository is empty)
    api("PUT", "/repos/%s/%s/contents/README.md" % (OWNER, REPO), {
        "message": "chore: seed repository",
        "content": base64.b64encode(b"# my-ltx-hub\n").decode("ascii"),
        "branch": BRANCH,
    })
    print("seeded empty repo", flush=True)

    # 4. create blobs
    entries = []
    for i, rel in enumerate(files):
        full = os.path.join(ROOT, rel)
        with open(full, "rb") as f:
            content = f.read()
        sha = api("POST", "/repos/%s/%s/git/blobs" % (OWNER, REPO), {
            "content": base64.b64encode(content).decode("ascii"),
            "encoding": "base64",
        })["sha"]
        mode = "100755" if (os.stat(full).st_mode & 0o111) else "100644"
        entries.append({"path": rel, "mode": mode, "type": "blob", "sha": sha})
        if (i + 1) % 10 == 0:
            print("  blobs %d/%d" % (i + 1, len(files)), flush=True)

    # 4. tree
    tree = api("POST", "/repos/%s/%s/git/trees" % (OWNER, REPO), {"tree": entries})["sha"]
    print("tree:", tree[:12], flush=True)

    # 5. parent commit (if any)
    parents = []
    try:
        ref = api("GET", "/repos/%s/%s/git/ref/heads/%s" % (OWNER, REPO, BRANCH))
        parents = [ref["object"]["sha"]]
        print("parent:", parents[0][:12], flush=True)
    except RuntimeError as e:
        if "404" not in str(e):
            raise

    # 6. commit
    commit = api("POST", "/repos/%s/%s/git/commits" % (OWNER, REPO), {
        "message": "feat: init my-ltx-hub from jasna-ltx-site",
        "tree": tree,
        "parents": parents,
        "author": {"name": "lanlande", "email": "lanlande@users.noreply.github.com"},
        "committer": {"name": "lanlande", "email": "lanlande@users.noreply.github.com"},
    })["sha"]
    print("commit:", commit[:12], flush=True)

    # 7. update / create ref
    if parents:
        api("PATCH", "/repos/%s/%s/git/refs/heads/%s" % (OWNER, REPO, BRANCH), {"sha": commit})
    else:
        api("POST", "/repos/%s/%s/git/refs" % (OWNER, REPO), {"ref": "refs/heads/" + BRANCH, "sha": commit})
    print("MAIN PUSHED OK -> https://github.com/%s/%s" % (OWNER, REPO), flush=True)

    # 8. trigger workflow dispatch so first sync runs immediately
    try:
        api("POST", "/repos/%s/%s/actions/workflows/sync.yml/dispatches" % (OWNER, REPO), {"ref": BRANCH})
        print("workflow dispatch triggered", flush=True)
    except Exception as e:
        print("workflow dispatch skipped:", str(e)[:120], flush=True)


if __name__ == "__main__":
    main()
