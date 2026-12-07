#!/usr/bin/env python3
"""Download the 5 GoFile parts of the joined MHXX ROM, join them, verify
MD5, upload the joined ROM to the user's MEGA account with rclone, verify
the remote size, and write mega_result.json.

Runs in GitHub Actions (ubuntu). The parts table and joined name/size/MD5
are PARSED (ast literal extraction, never executed) out of
ci/pixeldrain_upload.py, which stays the single source of truth: when its
constants are updated, this script follows automatically.

GoFile download uses the repo's ci/genwt.cjs (or genwt.js) + ci/wt.obf.js
for the website token, same recipe as ci/pixeldrain_upload.py.

MEGA credentials come from the environment variables MEGA_EMAIL and
MEGA_PASSWORD (GitHub repo secrets). rclone is configured purely through
RCLONE_CONFIG_MEGA_* environment variables; the password only ever exists
in rclone's obscured form outside this process's own environment.
MEGA account delivery has no public link, so the result JSON carries
url=null and proves delivery with ok=true plus the remote size.
"""
import ast
import glob
import hashlib
import json
import os
import subprocess
import sys
import urllib.request
import zipfile

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

CI_DIR = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(os.getcwd(), "joinwork")
os.makedirs(WORK, exist_ok=True)
RESULT_PATH = os.path.join(os.getcwd(), "mega_result.json")


def load_pixeldrain_constants():
    """Extract PARTS / JOINED_NAME / JOINED_SIZE / JOINED_MD5 literals from
    ci/pixeldrain_upload.py without importing or executing it."""
    path = os.path.join(CI_DIR, "pixeldrain_upload.py")
    with open(path, "r", encoding="utf-8") as f:
        tree = ast.parse(f.read(), filename=path)
    wanted = {"PARTS", "JOINED_NAME", "JOINED_SIZE", "JOINED_MD5"}
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in wanted:
            found[node.targets[0].id] = ast.literal_eval(node.value)
    missing = wanted - set(found)
    if missing:
        raise SystemExit("could not parse constants %s from %s"
                         % (sorted(missing), path))
    return (found["PARTS"], found["JOINED_NAME"], found["JOINED_SIZE"],
            found["JOINED_MD5"])


PARTS, JOINED_NAME, JOINED_SIZE, JOINED_MD5 = load_pixeldrain_constants()


def md5_of(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def get_token():
    req = urllib.request.Request(
        "https://api.gofile.io/accounts", data=b"{}", method="POST",
        headers={"Content-Type": "application/json", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)["data"]["token"]


def get_wt(token, page_url):
    tok_file = os.path.join(WORK, "token.txt")
    with open(tok_file, "w") as f:
        f.write(token)
    genwt = None
    for cand in ("genwt.cjs", "genwt.js"):
        p = os.path.join(CI_DIR, cand)
        if os.path.exists(p):
            genwt = p
            break
    assert genwt, "no genwt script in ci/"
    for attempt in range(3):
        p = subprocess.run(
            ["node", genwt, "x", tok_file, UA, page_url],
            cwd=CI_DIR, capture_output=True, text=True, timeout=180)
        if p.returncode == 0 and p.stdout.strip():
            return p.stdout.strip()
        print("genwt attempt", attempt + 1, "failed:", p.stderr[:500],
              flush=True)
    raise SystemExit("could not compute website token")


def fetch_link(token, wt, code, name):
    req = urllib.request.Request(
        "https://api.gofile.io/contents/" + code + "?wt=" + wt,
        headers={"X-Website-Token": wt,
                 "Authorization": "Bearer " + token, "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as r:
        data = json.load(r)["data"]
    if data.get("link") and data.get("name") == name:
        return data["link"]
    for child in (data.get("children") or {}).values():
        if child.get("name") == name:
            return child["link"]
    raise SystemExit("file %s not found in contents of %s" % (name, code))


def download_and_join():
    token = get_token()
    print("guest token acquired", flush=True)
    part_paths = []
    for code, name, size, md5 in PARTS:
        out = os.path.join(WORK, name)
        if not (os.path.exists(out) and os.path.getsize(out) == size
                and md5_of(out) == md5):
            wt = get_wt(token, "https://gofile.io/d/" + code)
            link = fetch_link(token, wt, code, name)
            print("downloading", name, size, "bytes", flush=True)
            subprocess.run(
                ["curl", "-sL", "-C", "-", "--retry", "5", "--retry-delay",
                 "5", "-b", "accountToken=" + token, "-A", UA,
                 "-o", out, link],
                check=True, timeout=3600)
        assert os.path.getsize(out) == size, "size mismatch " + name
        assert md5_of(out) == md5, "md5 mismatch " + name
        print("part OK", name, flush=True)
        part_paths.append(out)

    joined = os.path.join(WORK, JOINED_NAME)
    with open(joined, "wb") as out_f:
        for p in part_paths:
            with open(p, "rb") as in_f:
                for chunk in iter(lambda: in_f.read(1 << 22), b""):
                    out_f.write(chunk)
    assert os.path.getsize(joined) == JOINED_SIZE, "joined size mismatch"
    assert md5_of(joined) == JOINED_MD5, "joined md5 mismatch"
    print("JOIN OK", joined, JOINED_SIZE, JOINED_MD5, flush=True)
    return joined


def install_rclone():
    dest = os.path.join(WORK, "rclone-bin")
    existing = glob.glob(os.path.join(dest, "rclone-*-linux-amd64",
                                      "rclone"))
    if existing:
        return existing[0]
    os.makedirs(dest, exist_ok=True)
    zip_path = os.path.join(dest, "rclone.zip")
    print("downloading rclone", flush=True)
    subprocess.run(
        ["curl", "-sL", "--retry", "3", "-o", zip_path,
         "https://downloads.rclone.org/rclone-current-linux-amd64.zip"],
        check=True, timeout=600)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(dest)
    found = glob.glob(os.path.join(dest, "rclone-*-linux-amd64", "rclone"))
    assert found, "rclone binary not found after extract"
    binary = found[0]
    os.chmod(binary, 0o755)
    return binary


def upload_to_mega(joined, email, password):
    rclone = install_rclone()
    p = subprocess.run([rclone, "obscure", password],
                       capture_output=True, text=True, timeout=60)
    if p.returncode != 0 or not p.stdout.strip():
        raise SystemExit("rclone obscure failed: %s" % p.stderr[:500])
    env = dict(os.environ)
    env["RCLONE_CONFIG_MEGA_TYPE"] = "mega"
    env["RCLONE_CONFIG_MEGA_USER"] = email
    env["RCLONE_CONFIG_MEGA_PASS"] = p.stdout.strip()

    remote = "mega:" + JOINED_NAME
    print("uploading to MEGA as", remote, flush=True)
    p = subprocess.run([rclone, "copyto", joined, remote],
                       env=env, timeout=3600)
    if p.returncode != 0:
        raise SystemExit("rclone copyto failed rc=%d" % p.returncode)

    p = subprocess.run([rclone, "lsjson", remote],
                       env=env, capture_output=True, text=True, timeout=300)
    if p.returncode != 0:
        raise SystemExit("rclone lsjson failed rc=%d: %s"
                         % (p.returncode, p.stderr[:500]))
    try:
        listing = json.loads(p.stdout)
        mega_size = int(listing[0]["Size"])
    except (ValueError, IndexError, KeyError, TypeError):
        raise SystemExit("unparseable lsjson output: %s" % p.stdout[:500])
    if mega_size != JOINED_SIZE:
        raise SystemExit("MEGA size mismatch: remote %d != expected %d"
                         % (mega_size, JOINED_SIZE))
    print("MEGA UPLOAD OK remote size", mega_size, flush=True)
    return mega_size


def write_result(payload):
    with open(RESULT_PATH, "w") as f:
        json.dump(payload, f, indent=2)


def main():
    email = os.environ.get("MEGA_EMAIL", "").strip()
    password = os.environ.get("MEGA_PASSWORD", "")
    if not email or not password:
        raise SystemExit("MEGA_EMAIL / MEGA_PASSWORD are not set")

    joined = download_and_join()
    mega_size = upload_to_mega(joined, email, password)
    result = {"url": None, "name": JOINED_NAME, "size": JOINED_SIZE,
              "md5": JOINED_MD5, "mega_size": mega_size, "ok": True}
    write_result(result)
    print("DONE", json.dumps(result), flush=True)


if __name__ == "__main__":
    try:
        main()
    except SystemExit as e:
        msg = str(e) or "failed"
        if not os.path.exists(RESULT_PATH):
            write_result({"error": msg})
        print("FAILED:", msg, flush=True)
        sys.exit(1)
    except Exception as e:  # noqa: BLE001 - record any failure in the JSON
        if not os.path.exists(RESULT_PATH):
            write_result({"error": "%s: %s" % (type(e).__name__, e)})
        print("FAILED:", type(e).__name__, e, flush=True)
        sys.exit(1)
