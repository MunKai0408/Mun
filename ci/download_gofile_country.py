import hashlib
import json
import os
import subprocess
import sys
import urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
CODE = "pbSZB2Lq"
EXPECTED_MD5 = "85ae0a558f7adbbbac6e48d9908733e8"
EXPECTED_SIZE = 1381725303


def main():
    out = sys.argv[1]
    ci_dir = os.path.dirname(os.path.abspath(__file__))

    nv = subprocess.run(["node", "--version"], capture_output=True, text=True)
    print("node version:", nv.stdout.strip(), nv.stderr.strip(), flush=True)

    # 1. Guest account token.
    req = urllib.request.Request(
        "https://api.gofile.io/accounts", method="POST",
        headers={"User-Agent": UA},
    )
    with urllib.request.urlopen(req) as r:
        token = json.load(r)["data"]["token"]
    token_file = os.path.join(ci_dir, "gofile_token.txt")
    with open(token_file, "w") as f:
        f.write(token)
    print("guest token acquired", flush=True)

    # 2. Website token via node + wt.obf.js (genwt.cjs preferred).
    genwt = os.path.join(ci_dir, "genwt.cjs")
    if not os.path.exists(genwt):
        genwt = os.path.join(ci_dir, "genwt.js")
    wt = ""
    for attempt in range(3):
        p = subprocess.run(
            ["node", genwt, "x", token_file, UA,
             "https://gofile.io/d/" + CODE],
            cwd=ci_dir, capture_output=True, text=True,
        )
        if p.returncode == 0 and p.stdout.strip():
            wt = p.stdout.strip()
            break
        print("genwt attempt", attempt + 1, "failed rc =", p.returncode,
              flush=True)
        print("genwt stdout:", p.stdout, flush=True)
        print("genwt stderr:", p.stderr, flush=True)
    assert wt, "could not compute website token"
    print("website token computed, length", len(wt), flush=True)

    # 3. Resolve the direct download link.
    req = urllib.request.Request(
        "https://api.gofile.io/contents/" + CODE,
        headers={"User-Agent": UA, "Authorization": "Bearer " + token,
                 "X-Website-Token": wt},
    )
    with urllib.request.urlopen(req) as r:
        data = json.load(r)["data"]
    link = data["link"]
    print("downloading", data["name"], data["size"], "bytes", flush=True)

    # 4. Download with the accountToken cookie, then verify size + MD5.
    subprocess.run(
        ["curl", "-sL", "--retry", "5", "--retry-delay", "5",
         "-b", "accountToken=" + token, "-A", UA, "-o", out, link],
        check=True,
    )
    size = os.path.getsize(out)
    h = hashlib.md5()
    with open(out, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    print("downloaded size", size, "md5", h.hexdigest(), flush=True)
    assert size == EXPECTED_SIZE, "size mismatch"
    assert h.hexdigest() == EXPECTED_MD5, "md5 mismatch"
    print("DOWNLOAD OK", flush=True)


if __name__ == "__main__":
    main()
