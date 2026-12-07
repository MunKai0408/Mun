#!/usr/bin/env python3
"""Download the 5 GoFile parts of MHXX_Vietnamese_trimmed.3ds, join them,
verify MD5, upload the joined ROM to Pixeldrain, and write
pixeldrain_result.json.

Runs in GitHub Actions (ubuntu). Uses the repo's ci/genwt.cjs (or genwt.js)
+ ci/wt.obf.js for the GoFile website token, same recipe as
ci/join_parts.py. The Pixeldrain API key comes from the environment
variable PIXELDRAIN_API_KEY (a GitHub repo secret); Pixeldrain uses HTTP
Basic auth with an empty username and the API key as the password.
"""
import hashlib
import json
import os
import subprocess
import sys
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
PARTS = [
    ("UUle8Daq", "MHXX_Vietnamese_trimmed.3ds.part000", 576716800,
     "ea566ac82a08eb44cd6274e55c4b2f1f"),
    ("8CKr81cs", "MHXX_Vietnamese_trimmed.3ds.part001", 576716800,
     "19b1b35ecb3115bc142df2c3e462d74c"),
    ("hJTE4a4o", "MHXX_Vietnamese_trimmed.3ds.part002", 576716800,
     "d24aade25561d3378f39bdcbce27e9b7"),
    ("NpC2WxvU", "MHXX_Vietnamese_trimmed.3ds.part003", 576716800,
     "681693b8f11eb80aa7411b17e3754b42"),
    ("2be460Ez", "MHXX_Vietnamese_trimmed.3ds.part004", 62279680,
     "afdd28ba4cf4558c5d84c808c87a2116"),
]
JOINED_NAME = "MHXX_Vietnamese_v5_trimmed.3ds"
JOINED_SIZE = 2369146880
JOINED_MD5 = "ab2a83d35699ce6dcfa1cf83294cd1cc"

CI_DIR = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(os.getcwd(), "joinwork")
os.makedirs(WORK, exist_ok=True)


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


def main():
    api_key = os.environ.get("PIXELDRAIN_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("PIXELDRAIN_API_KEY is not set")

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

    # Upload to Pixeldrain: POST /api/file, multipart, HTTP Basic auth
    # with empty username and the API key as password.
    p = subprocess.run(
        ["curl", "-s", "-u", ":" + api_key,
         "-F", "file=@" + joined + ";filename=" + JOINED_NAME,
         "https://pixeldrain.com/api/file"],
        capture_output=True, text=True, timeout=3600)
    print("pixeldrain response:", p.stdout[:1000], flush=True)
    if p.returncode != 0:
        raise SystemExit("pixeldrain upload curl failed rc=%d: %s"
                         % (p.returncode, p.stderr[:500]))
    try:
        resp = json.loads(p.stdout)
    except ValueError:
        raise SystemExit("pixeldrain upload: unparseable response: %s"
                         % p.stdout[:500])
    if not resp.get("success") or not resp.get("id"):
        raise SystemExit("pixeldrain upload failed: %s"
                         % json.dumps(resp)[:500])
    file_id = resp["id"]
    url = "https://pixeldrain.com/u/" + file_id
    result = {"url": url, "id": file_id, "name": JOINED_NAME,
              "size": JOINED_SIZE, "md5": JOINED_MD5}
    with open("pixeldrain_result.json", "w") as f:
        json.dump(result, f, indent=2)
    print("UPLOAD OK", json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
