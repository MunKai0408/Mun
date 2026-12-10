#!/usr/bin/env bash
# Build unsigned iOS .ipa of Agent17 0.26.10 (Ren'Py 8.5.2), built-in
# Vietnamese (tl/vietnamese inside archive.rpa), zzz_vi.rpy bootstrap,
# zz_cheat.rpy (money 999999 + max 5 skills).
set -euxo pipefail

WORK="$PWD/work_agent17"
ROOT="$PWD"
mkdir -p "$WORK"
cd "$WORK"

# ---------------------------------------------------------------- download game from GoFile
# Resolve direct link via GoFile API (guest token + X-Website-Token wt).
python3 - <<'PY'
import hashlib, json, subprocess, time

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

def curl(args):
    for i in range(10):
        p = subprocess.run(["curl", "-s", "--max-time", "90", "-H", f"User-Agent: {UA}"] + args,
                           capture_output=True, text=True)
        if p.returncode == 0 and p.stdout.strip():
            return p.stdout
        print("curl retry", i, p.returncode, p.stdout[:200])
        time.sleep(5)
    raise SystemExit("GoFile API curl failed")

token = json.loads(curl(["-X", "POST", "https://api.gofile.io/accounts"]))["data"]["token"]
w = int(time.time() // 14400)
wt = hashlib.sha256(f"{UA}::en-US::{token}::{w}::12af056dacea0b".encode()).hexdigest()
out = curl(["-H", f"Authorization: Bearer {token}", "-H", f"X-Website-Token: {wt}",
            "-H", "X-BL: en-US",
            "https://api.gofile.io/contents/J1AyIsho?cache=true"])
data = json.loads(out)
print("contents status:", data.get("status"))
assert data.get("status") == "ok", data
info = data["data"]
assert info["size"] == 2820230828, info["size"]
open("gofile_link.txt", "w").write(info["link"])
open("gofile_token.txt", "w").write(token)
print("direct link:", info["link"])
PY
LINK="$(cat gofile_link.txt)"
TOKEN="$(cat gofile_token.txt)"
for i in $(seq 1 40); do
  curl -sL -C - -H "Cookie: accountToken=$TOKEN" -o game.zip "$LINK" || true
  SZ=$(stat -f %z game.zip 2>/dev/null || stat -c %s game.zip)
  echo "attempt $i size $SZ"
  if [ "$SZ" = "2820230828" ]; then break; fi
  sleep 5
done
SZ=$(stat -f %z game.zip 2>/dev/null || stat -c %s game.zip)
[ "$SZ" = "2820230828" ] || { echo "DOWNLOAD INCOMPLETE: $SZ"; exit 1; }
SHA=$(shasum -a 256 game.zip | awk '{print $1}')
[ "$SHA" = "40d0b1d3befb5566ae781a327224cec2cb31a80057079ed916a672cd7b2eab42" ] || { echo "SHA256 MISMATCH: $SHA"; exit 1; }
echo "source verified: $SZ bytes sha256 $SHA"

# ---------------------------------------------------------------- extract + assemble
unzip -q game.zip -d extracted
APP_RES="$WORK/extracted/Agent17.app/Contents/Resources"
GAME_SRC="$APP_RES/autorun/game"
ls -la "$GAME_SRC"
PROJ="$WORK/project"
mkdir -p "$PROJ"
cp -R "$GAME_SRC" "$PROJ/game"
rm -rf "$PROJ/game/cache"
cp "$ROOT/ci/vi_mod_agent17/game/zzz_vi.rpy" "$PROJ/game/"
cp "$ROOT/ci/zz_cheat.rpy" "$PROJ/game/"
ls -la "$PROJ/game" | head -30
if [ -f "$APP_RES/icon.icns" ]; then
  sips -s format png "$APP_RES/icon.icns" --out "$WORK/icon.png" || true
  if [ -f "$WORK/icon.png" ]; then
    sips -z 1024 1024 "$WORK/icon.png" --out "$PROJ/ios-icon.png" || true
  fi
fi

# ---------------------------------------------------------------- Ren'Py SDK 8.5.2 + renios
cd "$WORK"
curl -sL -o sdk.zip https://www.renpy.org/dl/8.5.2/renpy-8.5.2-sdk.zip
curl -sL -o renios.zip https://www.renpy.org/dl/8.5.2/renpy-8.5.2-renios.zip
curl -sL -o rapt.zip https://www.renpy.org/dl/8.5.2/renpy-8.5.2-rapt.zip
unzip -q sdk.zip
unzip -q rapt.zip -d renpy-8.5.2-sdk
unzip -q renios.zip -d renpy-8.5.2-sdk
SDK="$WORK/renpy-8.5.2-sdk"
ls "$SDK/renios"
if [ "$(uname -m)" = "arm64" ]; then
  /usr/bin/pgrep -q oahd || softwareupdate --install-rosetta --agree-to-license || true
fi

# Launch/compile check of the project scripts (catches duplicate
# translation / cheat syntax errors before ios_create).
SDL_VIDEODRIVER=dummy "$SDK/renpy.sh" "$PROJ" compile || echo "COMPILE STEP RETURNED NONZERO (continuing to ios_create check)"

# ---------------------------------------------------------------- create Xcode project
python3 - "$SDK/launcher/game/ios.rpy" <<'PY'
import sys
fn = sys.argv[1]
s = open(fn, encoding="utf-8").read()
old = """    def ios_create(p=None, gui=True, target=None):
        project.current.update_dump(force=True, gui=gui)

        name = project.current.dump.get("name", None)
        version = project.current.dump.get("version", None)"""
new = """    def ios_create(p=None, gui=True, target=None):
        if p is None:
            p = project.current

        p.update_dump(force=True, gui=gui)

        name = p.dump.get("name", None)
        version = p.dump.get("version", None)"""
if old in s:
    open(fn, "w", encoding="utf-8").write(s.replace(old, new))
    print("IOS.RPY PATCHED")
elif "p.update_dump" in s or "if p is None" in s:
    print("IOS.RPY ALREADY USES PASSED PROJECT - NO PATCH NEEDED")
else:
    print("ios.rpy ios_create block not recognized; continuing unpatched")
PY
rm -f "$SDK/launcher/game/ios.rpyc"
if [ ! -f "$PROJ/update.pem" ]; then
  SDKPY="$SDK/lib/py3-mac-universal/python"
  if [ ! -x "$SDKPY" ]; then
    SDKPY="$(find "$SDK/lib" -maxdepth 2 -name python -type f | head -1)"
  fi
  echo "SDKPY=$SDKPY"
  "$SDKPY" -c "import ecdsa; open('$PROJ/update.pem','wb').write(ecdsa.SigningKey.generate(curve=ecdsa.NIST256p).to_pem())"
fi
DEST="$WORK/xcode"
"$SDK/renpy.sh" "$SDK/launcher" ios_create "$PROJ" "$DEST"
find "$DEST" -maxdepth 2 | head -60

# ---------------------------------------------------------------- build unsigned
XCPROJ="$(find "$DEST" -maxdepth 1 -name '*.xcodeproj' | head -1)"
echo "XCPROJ=$XCPROJ"
SCHEME="$(python3 - "$XCPROJ" <<'PY'
import json, subprocess, sys
out = subprocess.run(["xcodebuild", "-project", sys.argv[1], "-list", "-json"],
                     capture_output=True, text=True, check=True).stdout
print(json.loads(out)["project"]["schemes"][0])
PY
)"
echo "SCHEME=$SCHEME"
xcodebuild -project "$XCPROJ" -scheme "$SCHEME" -configuration Release \
  -destination 'generic/platform=iOS' -derivedDataPath "$WORK/dd" \
  CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGNING_IDENTITY="" \
  build

APP="$(find "$WORK/dd/Build/Products/Release-iphoneos" -maxdepth 1 -name '*.app' | head -1)"
echo "APP=$APP"
ls -la "$APP"
du -sh "$APP"
# Verify cheat + bootstrap + archive inside the built app
find "$APP" -name 'zz_cheat*' -o -name 'zzz_vi*' -o -name 'archive.rpa' | head
plutil -p "$APP/Info.plist" | head -40

# ---------------------------------------------------------------- package IPA
mkdir -p "$WORK/pkg/Payload"
cp -R "$APP" "$WORK/pkg/Payload/"
cd "$WORK/pkg"
zip -qry "$WORK/Agent17-0.26.10.ipa" Payload
cd "$WORK"
ls -la "$WORK/Agent17-0.26.10.ipa"
unzip -l "$WORK/Agent17-0.26.10.ipa" | grep -E 'zz_cheat|zzz_vi|archive\.rpa|Info\.plist' | head -20

# ---------------------------------------------------------------- upload to GoFile
RESP="$(curl -s -F "file=@$WORK/Agent17-0.26.10.ipa" https://upload.gofile.io/uploadfile)"
echo "GOFILE RESPONSE: $RESP"
python3 - "$RESP" "$WORK/Agent17-0.26.10.ipa" "$WORK" <<'PY'
import hashlib, json, os, sys
resp = json.loads(sys.argv[1])
path = sys.argv[2]
h = hashlib.md5()
with open(path, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 22), b""):
        h.update(chunk)
result = {
    "gofile_status": resp.get("status"),
    "downloadPage": resp.get("data", {}).get("downloadPage"),
    "ipa_name": os.path.basename(path),
    "ipa_size": os.path.getsize(path),
    "ipa_md5": h.hexdigest(),
}
with open(os.path.join(sys.argv[3], "result.json"), "w") as f:
    json.dump(result, f, indent=2)
print("RESULT:", result)
assert resp.get("status") == "ok" and result["downloadPage"], "GoFile upload failed"
PY

echo "BUILD SCRIPT DONE"
