#!/usr/bin/env bash
# Build an unsigned iOS .ipa of "xxxFiles" 0.1.6 (Ren'Py 8.4.1) with the
# Vietnamese mod (tl/vietnamese, patched fonts, language registration).
#
# v2 vs v1: the stock archive.rpa is 4,393,552,118 B, which exceeds the
# 4 GiB classic-ZIP single-file limit and makes on-device signing tools
# fail at the repackaging step ("Dong goi khong thanh cong" at 100%).
# v2 splits the game data into TWO RPA-3.0 archives, each < 4 GiB:
#   archive.rpa  (scripts/images/audio, ~0.43 GiB)
#   movies.rpa   (308 webm movies,    ~3.66 GiB)
# Ren'Py 8.4.1 auto-loads every .rpa found in the game directory
# (renpy/loader.py index_archives), so no registration code is needed.
# The split is done on the runner by ci/rpa_split.py, which verifies
# every file's MD5 against the source archive before continuing.
set -euxo pipefail

WORK="$PWD/work_xxx"
ROOT="$PWD"
mkdir -p "$WORK"

# ---------------------------------------------------------------- download game
# Pixeldrain direct file API; resume loop until the size matches the listing.
cd "$WORK"
for i in $(seq 1 40); do
  curl -sL -C - -o game.zip "https://pixeldrain.com/api/file/GonEwEiB?download" || true
  SZ=$(stat -f %z game.zip 2>/dev/null || stat -c %s game.zip)
  echo "attempt $i size $SZ"
  if [ "$SZ" = "4443466781" ]; then break; fi
  sleep 5
done
SZ=$(stat -f %z game.zip 2>/dev/null || stat -c %s game.zip)
[ "$SZ" = "4443466781" ] || { echo "DOWNLOAD INCOMPLETE: $SZ"; exit 1; }
shasum -a 256 game.zip

# ---------------------------------------------------------------- extract game
unzip -q game.zip -d extracted
APP_RES="$WORK/extracted/xxxFiles.app/Contents/Resources"
GAME_SRC="$APP_RES/autorun/game"
ls -la "$GAME_SRC"
rm -f game.zip

# ---------------------------------------------------------------- assemble project
PROJ="$WORK/project"
mkdir -p "$PROJ"
cp -R "$GAME_SRC" "$PROJ/game"
rm -rf "$PROJ/game/cache"
# The extracted stock copy is dead weight from here on.
rm -f "$GAME_SRC/archive.rpa"

# Vietnamese mod files shipped in this repo (tl/vietnamese translations,
# zzz_vi.rpy language registration, patched screens.rpy with the Tiếng Việt
# button, gallery labels). Loose files override archived ones at runtime.
cp -R "$ROOT/ci/vi_mod_xxx/game/." "$PROJ/game/"
ls "$PROJ/game/tl/vietnamese" | head

# Patched fonts (Vietnamese glyphs merged in), shipped base64-encoded
# because the repo push channel is text-only. (BSD base64 on macOS takes
# no positional input file, so decode with python3 instead.)
decode_b64() { python3 -c "import base64,sys; open(sys.argv[2],'wb').write(base64.b64decode(open(sys.argv[1]).read()))" "$1" "$2"; }
decode_b64 "$ROOT/ci/fonts_b64/Dialog Regular.ttf.b64" "$PROJ/game/gui/fonts/Dialog Regular.ttf"
decode_b64 "$ROOT/ci/fonts_b64/Lato-Regular.ttf.b64" "$PROJ/game/gui/fonts/Lato-Regular.ttf"
decode_b64 "$ROOT/ci/fonts_b64/AtkinsonHyperlegible-Bold.ttf.b64" "$PROJ/game/gui/fonts/AtkinsonHyperlegible-Bold.ttf"
decode_b64 "$ROOT/ci/fonts_b64/Aller_Rg.ttf.b64" "$PROJ/game/phone/assets/Aller_Rg.ttf"
cat "$ROOT"/ci/fonts_b64/Metropolis-Regular.otf.b64.part* | python3 -c "import base64,sys; open(sys.argv[1],'wb').write(base64.b64decode(sys.stdin.read()))" "$PROJ/game/phone/assets/Metropolis-Regular.otf"
ls -la "$PROJ/game/gui/fonts" "$PROJ/game/phone/assets"

# ------------------------------------------------------- v2: split the archive
# Repack the stock archive.rpa into archive.rpa + movies.rpa (both < 4 GiB).
# rpa_split.py fails the build unless every file verifies byte-identical.
python3 "$ROOT/ci/rpa_split.py" "$PROJ/game/archive.rpa" "$WORK/split_out"
mv "$WORK/split_out/archive.rpa" "$PROJ/game/archive.rpa"
mv "$WORK/split_out/movies.rpa" "$PROJ/game/movies.rpa"
rm -rf "$WORK/split_out"
ls -la "$PROJ/game/"*.rpa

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
curl -sL -o sdk.zip https://www.renpy.org/dl/8.4.1/renpy-8.4.1-sdk.zip
curl -sL -o renios.zip https://www.renpy.org/dl/8.4.1/renpy-8.4.1-renios.zip
unzip -q sdk.zip
curl -sL -o rapt.zip https://www.renpy.org/dl/8.4.1/renpy-8.4.1-rapt.zip
unzip -q rapt.zip -d renpy-8.4.1-sdk
unzip -q renios.zip -d renpy-8.4.1-sdk
SDK="$WORK/renpy-8.4.1-sdk"
ls "$SDK/renios"
ls "$SDK/rapt"

# The SDK's macOS binaries are x86_64; make sure Rosetta exists on arm64 runners.
if [ "$(uname -m)" = "arm64" ]; then
  /usr/bin/pgrep -q oahd || softwareupdate --install-rosetta --agree-to-license || true
fi

# ---------------------------------------------------------------- create Xcode project
# Ren'Py 8.4.1's ios_create_command passes its project argument correctly
# (verified in the SDK source), so no ios.rpy patch is needed here.
# iOS builds set game_only_update -> include_update, so ios_create's
# Distributor calls make_key_pem(), which READS a valid ECDSA update.pem
# from the project dir and crashes (FileNotFoundError) when it is absent
# (v1 run #3 failed exactly here). Generate one with the SDK's own python
# (it bundles ecdsa) — same recipe as the launcher's "Generate Update Key".
if [ ! -f "$PROJ/update.pem" ]; then
  "$SDK/lib/py3-mac-universal/python" -c "import ecdsa; open('$PROJ/update.pem','wb').write(ecdsa.SigningKey.generate(curve=ecdsa.NIST256p).to_pem())"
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
zip -qry "$WORK/xxxFiles_v2.ipa" Payload
cd "$WORK"
ls -la "$WORK/xxxFiles_v2.ipa"
unzip -l "$WORK/xxxFiles_v2.ipa" | head -20

# ---------------------------------------------------------------- upload to GoFile
RESP="$(curl -s -F "file=@$WORK/xxxFiles_v2.ipa" https://upload.gofile.io/uploadfile)"
echo "GOFILE RESPONSE: $RESP"
python3 - "$RESP" "$WORK/xxxFiles_v2.ipa" "$WORK" <<'PY'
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
