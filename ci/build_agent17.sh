#!/usr/bin/env bash
# Build an unsigned iOS .ipa of "Agent17" 0.24.5 (Ren'Py 8.3.0) with the
# Vietnamese mod (cleaned tl/vietnamese shipped by the game itself,
# zzz_vi.rpy language bootstrap). No font patching: the game routes
# Vietnamese text through arial.ttf, which covers Vietnamese.
set -euxo pipefail

WORK="$PWD/work_agent17"
ROOT="$PWD"
mkdir -p "$WORK"

# ---------------------------------------------------------------- download game
# Pixeldrain direct file API; resume loop until size + sha256 match.
cd "$WORK"
for i in $(seq 1 40); do
  curl -sL -C - -o game.zip "https://pixeldrain.com/api/file/k184DrKQ?download" || true
  SZ=$(stat -f %z game.zip 2>/dev/null || stat -c %s game.zip)
  echo "attempt $i size $SZ"
  if [ "$SZ" = "2235165545" ]; then break; fi
  sleep 5
done
SZ=$(stat -f %z game.zip 2>/dev/null || stat -c %s game.zip)
[ "$SZ" = "2235165545" ] || { echo "DOWNLOAD INCOMPLETE: $SZ"; exit 1; }
SHA=$(shasum -a 256 game.zip | awk '{print $1}')
[ "$SHA" = "891bc33f82ed18b339afd45071a5b698f2d3d764644f41e2be062fa78163fb24" ] || { echo "SHA256 MISMATCH: $SHA"; exit 1; }

# ---------------------------------------------------------------- extract game
unzip -q game.zip -d extracted
APP_RES="$WORK/extracted/Agent17.app/Contents/Resources"
GAME_SRC="$APP_RES/autorun/game"
ls -la "$GAME_SRC"

# ---------------------------------------------------------------- assemble project
PROJ="$WORK/project"
mkdir -p "$PROJ"
cp -R "$GAME_SRC" "$PROJ/game"
rm -rf "$PROJ/game/cache"

# Vietnamese mod files shipped in this repo (cleaned tl/vietnamese +
# zzz_vi.rpy). Loose files override archived ones at runtime.
cp -R "$ROOT/ci/vi_mod_agent17/game/." "$PROJ/game/"
ls "$PROJ/game/tl/vietnamese/script" | head

# Optional app icon from the Mac bundle (ios_populate tolerates its absence).
if [ -f "$APP_RES/icon.icns" ]; then
  sips -s format png "$APP_RES/icon.icns" --out "$WORK/icon.png" || true
  if [ -f "$WORK/icon.png" ]; then
    sips -z 1024 1024 "$WORK/icon.png" --out "$PROJ/ios-icon.png" || true
  fi
fi
ls -la "$PROJ"

# ---------------------------------------------------------------- Ren'Py SDK + renios
# The shipped game was built with SDK 8.3.0.24082114 (vc_version.py in the
# app); renpy.org/dl/8.3.0/ serves the 8.3.0 release zips under short names.
cd "$WORK"
curl -sL -o sdk.zip https://www.renpy.org/dl/8.3.0/renpy-8.3.0-sdk.zip
curl -sL -o renios.zip https://www.renpy.org/dl/8.3.0/renpy-8.3.0-renios.zip
unzip -q sdk.zip
curl -sL -o rapt.zip https://www.renpy.org/dl/8.3.0/renpy-8.3.0-rapt.zip
unzip -q rapt.zip -d renpy-8.3.0-sdk
unzip -q renios.zip -d renpy-8.3.0-sdk
SDK="$WORK/renpy-8.3.0-sdk"
ls "$SDK/renios"
ls "$SDK/rapt"

# The SDK's macOS binaries are x86_64; make sure Rosetta exists on arm64 runners.
if [ "$(uname -m)" = "arm64" ]; then
  /usr/bin/pgrep -q oahd || softwareupdate --install-rosetta --agree-to-license || true
fi

# ---------------------------------------------------------------- create Xcode project
# Ren'Py 8.0.3's ios_create ignores its project argument when building the
# dump and uses project.current instead (the bundled tutorial when run
# headless), so the Xcode project would be named "RenPyTutorialGame".
# 8.3.0 is from the same era: patch ios.rpy the same way IF the buggy block
# is present; if the SDK already uses the passed project, skip the patch.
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
    raise SystemExit("ios.rpy ios_create block not recognized - SDK layout changed?")
PY
rm -f "$SDK/launcher/game/ios.rpyc"

# iOS builds set game_only_update -> include_update, so ios_create's
# Distributor calls make_key_pem(), which READS a valid ECDSA update.pem
# from the project dir and crashes (FileNotFoundError) when it is absent
# (xxxFiles 8.4.1 run #3 failed exactly here). Generate one with the SDK's
# own python (it bundles ecdsa) — same recipe as the launcher's
# "Generate Update Key". Harmless if this SDK version does not need it.
if [ ! -f "$PROJ/update.pem" ]; then
  SDKPY="$SDK/lib/py3-mac-universal/python"
  if [ ! -x "$SDKPY" ]; then
    SDKPY="$(find "$SDK/lib" -maxdepth 2 -name python -type f | head -1)"
  fi
  echo "SDKPY=$SDKPY"
  "$SDKPY" -c "import ecdsa; open('$PROJ/update.pem','wb').write(ecdsa.SigningKey.generate(curve=ecdsa.NIST256p).to_pem())"
  echo "generated $PROJ/update.pem"
fi
DEST="$WORK/xcode"
"$SDK/renpy.sh" "$SDK/launcher" ios_create "$PROJ" "$DEST"
echo "--- Xcode project tree ---"
find "$DEST" -maxdepth 2 | head -60

# ---------------------------------------------------------------- build unsigned
XCPROJ="$(find "$DEST" -maxdepth 1 -name '*.xcodeproj' | head -1)"
echo "XCPROJ=$XCPROJ"
SCHEME="$(python3 - "$XCPROJ" <<'PY'
import json
import subprocess
import sys

out = subprocess.run(
    ["xcodebuild", "-project", sys.argv[1], "-list", "-json"],
    capture_output=True, text=True, check=True).stdout
info = json.loads(out)
schemes = info["project"]["schemes"]
print(schemes[0])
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

# ---------------------------------------------------------------- package IPA
mkdir -p "$WORK/pkg/Payload"
cp -R "$APP" "$WORK/pkg/Payload/"
cd "$WORK/pkg"
zip -qry "$WORK/Agent17.ipa" Payload
cd "$WORK"
ls -la "$WORK/Agent17.ipa"
unzip -l "$WORK/Agent17.ipa" | head -20

# ---------------------------------------------------------------- upload to GoFile
RESP="$(curl -s -F "file=@$WORK/Agent17.ipa" https://upload.gofile.io/uploadfile)"
echo "GOFILE RESPONSE: $RESP"
python3 - "$RESP" "$WORK/Agent17.ipa" "$WORK" <<'PY'
import hashlib
import json
import os
import sys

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
