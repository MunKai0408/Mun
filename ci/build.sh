#!/usr/bin/env bash
# Build an unsigned iOS .ipa of the Ren'Py game "Cane and Able" 0.14 (Ren'Py 8.0.3).
set -euxo pipefail

WORK="$PWD/work"
mkdir -p "$WORK"

# ---------------------------------------------------------------- download game
python3 ci/download_gofile.py "$WORK/game.zip"

# ---------------------------------------------------------------- extract game
python3 -m pip install --quiet pyzipper pycryptodomex
python3 - "$WORK" <<'PY'
import os
import sys

import pyzipper

work = sys.argv[1]
with pyzipper.AESZipFile(os.path.join(work, "game.zip")) as z:
    z.extractall(os.path.join(work, "extracted"), pwd=b"Mod18")
print("EXTRACT OK")
PY

APP_RES="$WORK/extracted/CaneandAble.app/Contents/Resources"
GAME_SRC="$APP_RES/autorun/game"
ls -la "$GAME_SRC"

# ---------------------------------------------------------------- assemble project
PROJ="$WORK/project"
mkdir -p "$PROJ"
cp -R "$GAME_SRC" "$PROJ/game"

# Optional app icon from the Mac bundle (ios_populate tolerates its absence).
if [ -f "$APP_RES/icon.icns" ]; then
  sips -s format png "$APP_RES/icon.icns" --out "$WORK/icon.png" || true
  if [ -f "$WORK/icon.png" ]; then
    sips -z 1024 1024 "$WORK/icon.png" --out "$PROJ/ios-icon.png" || true
  fi
fi
ls -la "$PROJ"

# ---------------------------------------------------------------- Ren'Py SDK + renios
cd "$WORK"
curl -sL -o sdk.zip https://www.renpy.org/dl/8.0.3/renpy-8.0.3-sdk.zip
curl -sL -o renios.zip https://www.renpy.org/dl/8.0.3/renpy-8.0.3-renios.zip
unzip -q sdk.zip
curl -sL -o rapt.zip https://www.renpy.org/dl/8.0.3/renpy-8.0.3-rapt.zip
unzip -q rapt.zip -d renpy-8.0.3-sdk
unzip -q renios.zip -d renpy-8.0.3-sdk
SDK="$WORK/renpy-8.0.3-sdk"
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
# Patch ios.rpy to use the passed project, then drop its stale .rpyc so the
# launcher recompiles the edited file.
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
assert old in s, "ios.rpy ios_create block not found - SDK layout changed?"
open(fn, "w", encoding="utf-8").write(s.replace(old, new))
print("IOS.RPY PATCHED")
PY
rm -f "$SDK/launcher/game/ios.rpyc"

DEST="$WORK/xcode"
"$SDK/renpy.sh" "$SDK/launcher" ios_create "$PROJ" "$DEST"
echo "--- Xcode project tree ---"
find "$DEST" -maxdepth 2 | head -60

# ---------------------------------------------------------------- build unsigned
XCPROJ="$(find "$DEST" -maxdepth 1 -name '*.xcodeproj' | head -1)"
echo "XCPROJ=$XCPROJ"
xcodebuild -project "$XCPROJ" -scheme "Cane and Able" -configuration Release \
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
zip -qry "$WORK/CaneAndAble.ipa" Payload
cd "$WORK"
ls -la "$WORK/CaneAndAble.ipa"
unzip -l "$WORK/CaneAndAble.ipa" | head -20

# ---------------------------------------------------------------- upload to GoFile
RESP="$(curl -s -F "file=@$WORK/CaneAndAble.ipa" https://upload.gofile.io/uploadfile)"
echo "GOFILE RESPONSE: $RESP"
python3 - "$RESP" "$WORK/CaneAndAble.ipa" "$WORK" <<'PY'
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
