#!/usr/bin/env bash
# Repack Agent17-0.26.10.ipa (GoFile AAWJEVnN) into mod + clean variants
# with simplified app/executable name Agent17.app/Agent17 (ESign crash fix
# hypothesis: spaces/dots in 'Agent17 0.26.10.app'). Upload both to GoFile.
set -euo pipefail
mkdir -p work_agent17
cd work_agent17

python3 - <<'PY'
import hashlib, json, subprocess, time
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
def curl(args):
    for i in range(10):
        p = subprocess.run(["curl","-s","--max-time","90","-H",f"User-Agent: {UA}"]+args,
                           capture_output=True, text=True)
        if p.returncode == 0 and p.stdout.strip():
            return p.stdout
        print("curl retry", i, p.returncode); time.sleep(5)
    raise SystemExit("GoFile API failed")
tok = json.loads(curl(["-X","POST","https://api.gofile.io/accounts"]))["data"]["token"]
w = int(time.time()//14400)
wt = hashlib.sha256(f"{UA}::en-US::{tok}::{w}::12af056dacea0b".encode()).hexdigest()
data = json.loads(curl(["-H",f"Authorization: Bearer {tok}","-H",f"X-Website-Token: {wt}",
                        "-H","X-BL: en-US","https://api.gofile.io/contents/AAWJEVnN?cache=true"]))
assert data.get("status") == "ok", data.get("status")
info = list(data["data"]["children"].values())[0]
assert info["size"] == 2798462213 and info["md5"] == "be1407636036c81ea41bf80db1963aa1", info
open("link.txt","w").write(info["link"]); open("tok.txt","w").write(tok)
print("resolved", info["name"], info["size"])
PY
LINK="$(cat link.txt)"; TOKEN="$(cat tok.txt)"
for i in $(seq 1 40); do
  curl -sL -C - -H "Cookie: accountToken=$TOKEN" -o orig.ipa "$LINK" || true
  SZ=$(stat -f %z orig.ipa 2>/dev/null || stat -c %s orig.ipa)
  echo "attempt $i size $SZ"
  [ "$SZ" = "2798462213" ] && break
  sleep 5
done
[ "$(stat -f %z orig.ipa 2>/dev/null || stat -c %s orig.ipa)" = "2798462213" ]
MD5=$(md5 -q orig.ipa 2>/dev/null || md5sum orig.ipa | awk '{print $1}')
[ "$MD5" = "be1407636036c81ea41bf80db1963aa1" ] || { echo "MD5 MISMATCH $MD5"; exit 1; }
echo "orig verified md5 $MD5"

pip3 install --quiet pillow || pip3 install --quiet --break-system-packages pillow
python3 - <<'PY'
import zipfile, shutil
z = zipfile.ZipFile("orig.ipa")
name = "Payload/Agent17 0.26.10.app/base/game/archive.rpa"
with z.open(name) as fin, open("archive.rpa", "wb") as fout:
    shutil.copyfileobj(fin, fout, 1048576)
print("extracted archive.rpa")
PY
cat > compress_rpa.py <<'PY'
import pickle, zlib, os, io
from multiprocessing import Pool
from PIL import Image
SRC = "archive.rpa"; DST = "archive_small.rpa"; KEY = 0x42424242
f = open(SRC, 'rb'); h = f.readline().split(); f.seek(int(h[1], 16))
IDX = pickle.loads(zlib.decompress(f.read())); f.close()
def process(name):
    with open(SRC, 'rb') as fh:
        e = IDX[name][0]; fh.seek(e[0] ^ KEY); data = fh.read(e[1] ^ KEY)
    if name.lower().endswith('.webp') and len(data) > 20000:
        try:
            im = Image.open(io.BytesIO(data)); im.load()
            if im.mode not in ('RGB', 'RGBA'):
                im = im.convert('RGBA' if 'A' in im.mode else 'RGB')
            buf = io.BytesIO(); im.save(buf, 'WEBP', quality=70, method=1)
            new = buf.getvalue()
            if len(new) < len(data):
                return name, new
        except Exception as ex:
            print('FAIL', name, ex, flush=True)
    return name, data
if __name__ == '__main__':
    names = sorted(IDX.keys()); results = {}; done = 0
    with Pool(4) as pool:
        for name, data in pool.imap_unordered(process, names, chunksize=16):
            results[name] = data; done += 1
            if done % 2000 == 0:
                print(done, flush=True)
    header = b'RPA-3.0 %016x %08x\n' % (0, KEY); new_idx = {}
    with open(DST, 'wb') as out:
        out.write(header)
        for name in names:
            data = results[name]; pos = out.tell(); out.write(data)
            new_idx[name] = [(pos ^ KEY, len(data) ^ KEY, b'')]
        off = out.tell(); out.write(zlib.compress(pickle.dumps(new_idx, protocol=2)))
        out.seek(0); out.write(b'RPA-3.0 %016x %08x\n' % (off, KEY))
    print('small rpa', os.path.getsize(DST), flush=True)
    f = open(DST, 'rb'); h = f.readline().split(); f.seek(int(h[1], 16))
    idx2 = pickle.loads(zlib.decompress(f.read()))
    assert len(idx2) == len(IDX) and set(idx2) == set(IDX)
    print('rpa verify ok', len(idx2))
PY
python3 compress_rpa.py
python3 - <<'PY'
import zipfile, plistlib, shutil
OLD = "Payload/Agent17 0.26.10.app/"; NEW = "Payload/Agent17.app/"
def build(out, drop):
    zin = zipfile.ZipFile("orig.ipa")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=1, allowZip64=True) as zo:
        p = zipfile.ZipInfo("Payload/"); p.external_attr = 0o40755 << 16; p.create_system = 3
        zo.writestr(p, b"")
        for i in zin.infolist():
            if not i.filename.startswith(OLD):
                continue
            rel = i.filename[len(OLD):]
            if rel in drop:
                continue
            if rel == "Agent17 0.26.10":
                rel = "Agent17"
            zi = zipfile.ZipInfo(NEW + rel, date_time=i.date_time)
            zi.external_attr = i.external_attr; zi.create_system = 3
            zi.compress_type = zipfile.ZIP_DEFLATED
            if rel == "Info.plist":
                pl = plistlib.loads(zin.read(i))
                pl["CFBundleExecutable"] = "Agent17"; pl["CFBundleName"] = "Agent17"; pl["CFBundleDisplayName"] = "Agent17"
                zo.writestr(zi, plistlib.dumps(pl, fmt=plistlib.FMT_BINARY))
            elif i.is_dir():
                zo.writestr(zi, b"")
            elif rel == "base/game/archive.rpa":
                with open("archive_small.rpa", "rb") as fin, zo.open(zi, "w", force_zip64=True) as fout:
                    shutil.copyfileobj(fin, fout, 1048576)
            else:
                with zin.open(i) as fin, zo.open(zi, "w", force_zip64=True) as fout:
                    shutil.copyfileobj(fin, fout, 1048576)
    z = zipfile.ZipFile(out); names = z.namelist()
    assert z.testzip() is None
    pl = plistlib.loads(z.read("Payload/Agent17.app/Info.plist"))
    assert pl["CFBundleExecutable"] == "Agent17" and pl["CFBundleIdentifier"] == "com.domain.Agent1702610"
    print(out, "entries", len(names), "cheat", any("zz_cheat" in n for n in names), "zzz_vi", any("zzz_vi" in n for n in names))
build("Agent17-0.26.10-mod-small.ipa", set())
build("Agent17-0.26.10-clean-small.ipa", {"base/game/zz_cheat.rpyc", "base/game/zzz_vi.rpyc"})
PY

python3 - <<'PY'
import subprocess, json, hashlib, os
result={}
for key,f in (("mod","Agent17-0.26.10-mod-small.ipa"),("clean","Agent17-0.26.10-clean-small.ipa")):
    md5=hashlib.md5(open(f,"rb").read()).hexdigest()
    size=os.path.getsize(f)
    print(f,size,md5,flush=True)
    out=subprocess.run(["curl","-s","-F",f"file=@{f}","https://upload.gofile.io/uploadfile"],
                       capture_output=True,text=True,timeout=1800)
    print("upload resp len",len(out.stdout))
    d=json.loads(out.stdout); assert d["status"]=="ok", d
    info=d["data"]
    assert info["size"]==size and info["md5"]==md5, info
    result[key]={"ipa_name":f,"ipa_size":size,"ipa_md5":md5,"downloadPage":info["downloadPage"]}
    print(key,info["downloadPage"])
json.dump(result,open("result.json","w"),indent=2)
print(json.dumps(result,indent=2))
PY
echo REPACK_DONE
