import base64, json, os, subprocess, sys, urllib.request
ROOT = os.path.dirname(os.path.abspath(__file__))
TOKEN = os.environ.get("GH_TOKEN", "")
OWNER, REPO, BRANCH = "ilanlande", "my-ltx-hub", "main"
API = "https://api.github.com"
if not TOKEN:
    raise SystemExit("set GH_TOKEN first")
def api(method, path, data=None):
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(API + path, data=body, method=method)
    req.add_header("Authorization", "Bearer " + TOKEN)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "my-ltx-hub-push")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    if body: req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
        return json.loads(raw.decode("utf-8")) if raw else {}
sha = sys.argv[1]
files = subprocess.check_output(["git", "diff-tree", "--no-commit-id", "--name-only", "-r", sha], cwd=ROOT).decode("utf-8").splitlines()
print("changed files:", len(files), flush=True)
entries = []
for rel in files:
    full = os.path.join(ROOT, rel)
    if not os.path.exists(full):
        entries.append({"path": rel, "mode": "100644", "type": "blob", "sha": None})
        continue
    if os.stat(full).st_size > 1024 * 1024:
        # Reuse existing GitHub blob SHA for large unchanged assets; avoids 10MB+ API payload.
        local_sha = subprocess.check_output(["git", "hash-object", full], cwd=ROOT).decode().strip()
        try:
            remote_tree = api("GET", "/repos/%s/%s/git/trees/main?recursive=1" % (OWNER, REPO))
            match = next((t["sha"] for t in remote_tree["tree"] if t["path"] == rel and t["sha"] == local_sha), None)
        except Exception:
            match = None
        if match:
            print("  reused blob:", rel, flush=True)
            entries.append({"path": rel, "mode": "100644", "type": "blob", "sha": match})
            continue
        print("  SKIP large new blob:", rel, flush=True)
        continue
    with open(full, "rb") as f:
        content = f.read()
    b = api("POST", "/repos/%s/%s/git/blobs" % (OWNER, REPO), {"content": base64.b64encode(content).decode("ascii"), "encoding": "base64"})
    mode = "100755" if (os.stat(full).st_mode & 0o111) else "100644"
    entries.append({"path": rel, "mode": mode, "type": "blob", "sha": b["sha"]})
print("blobs done", flush=True)
parent_ref = api("GET", "/repos/%s/%s/git/ref/heads/%s" % (OWNER, REPO, BRANCH))
parents = [parent_ref["object"]["sha"]]
base_tree = api("GET", "/repos/%s/%s/git/trees/%s?recursive=1" % (OWNER, REPO, parents[0]))["tree"]
existing = {t["path"]: {k: t[k] for k in ("path", "mode", "type", "sha")} for t in base_tree if t["type"] == "blob"}
for e in entries:
    if e["sha"] is None: existing.pop(e["path"], None)
    else: existing[e["path"]] = e
tree = api("POST", "/repos/%s/%s/git/trees" % (OWNER, REPO), {"tree": list(existing.values())})["sha"]
commit = api("POST", "/repos/%s/%s/git/commits" % (OWNER, REPO), {
    "message": "fix: remove _headers and _routes.json for Workers static assets", "tree": tree, "parents": parents,
    "author": {"name": "ilanlande", "email": "Yuqiuyewei@gmail.com"},
    "committer": {"name": "ilanlande", "email": "Yuqiuyewei@gmail.com"},
})["sha"]
api("PATCH", "/repos/%s/%s/git/refs/heads/%s" % (OWNER, REPO, BRANCH), {"sha": commit})
print("PUSHED OK:", commit, flush=True)
