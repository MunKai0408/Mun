#!/usr/bin/env bash
# Build an unsigned iOS .ipa of "xxxFiles" 0.1.6 (Ren'Py 8.4.1) with the
# Vietnamese mod (tl/vietnamese, patched fonts, language registration).
#
# v4 vs v3: same pipeline and same movie shrink (the >4 GiB total-size fix
# that made v3 installable). v4 only changes CONTENT of the mod:
#  - fonts re-merged with the full Vietnamese charset (U+0128/0129/0168/0169
#    were missing -> tofu boxes) + 6 alien-speech glyphs in Dialog Regular
#    + Wonderful Future.otf patched with its ~89 missing VN codepoints.
#  - zzz_vi.rpy adds the coreshaper override (fixes bold-glyph overlap)
#    and small-variant dialogue/namebox xpos (text inside the frame).
#  - tl: 8 previously-untranslated strings filled in, 1 orphan string
#    paired, 27 raw literals paired after wrapping their sources in _();
#    the 6 recompiled stock scripts ship as loose .rpyc (ci/rpyc_b64),
#    which shadow the archived copies.
#
# v3 vs v2: v2 fixed the >4 GiB SINGLE-file problem by splitting the game
# data into archive.rpa (0.43 GiB) + movies.rpa (3.66 GiB), but Hazie's
# on-device signing app STILL failed at the repackaging step
# ("Dong goi khong thanh cong" at 100.00%): the binding limit is the
# TOTAL IPA size > 4 GiB (v2 IPA = 4,434,930,284 B). His older games
# (1.67 GB / 1.37 GB total) package fine.
#
# v3 therefore shrinks the TOTAL under ~4.15 GB (hard wall 4 GiB =
# 4,294,967,295 B) by re-encoding only the worst-bitrate movies. The
# stock movies are VP9 at absurd bitrates (median 8.1 Mbps, top file
# 233 Mbps for 1080p60; total 45.4 min / 3.93 GB). ci/shrink_movies.py
# re-encodes in stages (bitrate >30 Mbps @ CRF 30, then >20 Mbps @ CRF 30,
# then >16 Mbps @ CRF 32), stopping as soon as the projected IPA total
# is <= 4.15 GB; every other file stays byte-identical. WebM VP9 alpha
# (ALPHA_MODE=1, 7 files incl. opening_video) is preserved by decoding
# with libvpx and encoding yuva420p; Opus audio is stream-copied.
# ci/rpa_pack_v3.py then rebuilds the two archives with the transcoded
# movies substituted, verifying every untouched file by MD5.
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
decode_b64 "$ROOT/ci/fonts_b64/Wonderful Future.otf.b64" "$PROJ/game/gui/fonts/Wonderful Future.otf"
ls -la "$PROJ/game/gui/fonts" "$PROJ/game/phone/assets"

# v4: stock scripts recompiled after wrapping raw display literals in _()
# (so the new tl strings pairs apply). Loose .rpyc shadows archived .rpyc.
decode_b64 "$ROOT/ci/rpyc_b64/cheat.rpyc.b64" "$PROJ/game/cheat.rpyc"
decode_b64 "$ROOT/ci/rpyc_b64/exploration__stats.rpyc.b64" "$PROJ/game/exploration/stats.rpyc"
decode_b64 "$ROOT/ci/rpyc_b64/exploration__area.rpyc.b64" "$PROJ/game/exploration/area.rpyc"
decode_b64 "$ROOT/ci/rpyc_b64/characters__data__character_template.rpyc.b64" "$PROJ/game/characters/data/character_template.rpyc"
decode_b64 "$ROOT/ci/rpyc_b64/exploration__inventory.rpyc.b64" "$PROJ/game/exploration/inventory.rpyc"
decode_b64 "$ROOT/ci/rpyc_b64/exploration__interact__locations__house_interact.rpyc.b64" "$PROJ/game/exploration/interact/locations/house_interact.rpyc"
ls -la "$PROJ/game/cheat.rpyc" "$PROJ/game/exploration/stats.rpyc" "$PROJ/game/exploration/inventory.rpyc"

# Optional app icon from the Mac bundle (ios_populate tolerates its absence).
if [ -f "$APP_RES/icon.icns" ]; then
  sips -s format png "$APP_RES/icon.icns" --out "$WORK/icon.png" || true
  if [ -f "$WORK/icon.png" ]; then
    sips -z 1024 1024 "$WORK/icon.png" --out "$PROJ/ios-icon.png" || true
  fi
fi
# Free the extracted Mac app; the project copy is self-contained now.
rm -rf "$WORK/extracted"
df -h . || true
ls -la "$PROJ"

# ------------------------------------------------------- v3: shrink + repack
# ffmpeg/ffprobe: preinstalled on some runner images; install if missing.
if ! command -v ffmpeg >/dev/null 2>&1 || ! command -v ffprobe >/dev/null 2>&1; then
  brew install ffmpeg
fi
ffmpeg -version | head -1
ffprobe -version | head -1

# Extract just the movies from the stock archive (3.93 GB).
python3 "$ROOT/ci/rpa_pack_v3.py" extract "$PROJ/game/archive.rpa" "$WORK/extracted_rpa" "movies/"
ls "$WORK/extracted_rpa/movies" | head

# Re-encode the worst-bitrate outliers until the projected IPA total is
# <= 4.15 GB. Exit code 3 = target not reached -> fail the build loudly.
mkdir -p "$WORK/repl"
SHRINK_RC=0
python3 "$ROOT/ci/shrink_movies.py" \
  --movies-dir "$WORK/extracted_rpa/movies" \
  --out-dir "$WORK/repl/movies" \
  --src-archive "$PROJ/game/archive.rpa" \
  --target-total 4150000000 \
  --stages "30000:30,20000:30,16000:32" || SHRINK_RC=$?
if [ "$SHRINK_RC" != "0" ]; then
  echo "SHRINK FAILED to reach target (rc=$SHRINK_RC)"; exit 1
fi
cp "$WORK/repl/movies/shrink_report.json" "$WORK/shrink_report.json" || true
rm -rf "$WORK/extracted_rpa"

# Rebuild archive.rpa + movies.rpa with the transcoded movies substituted;
# the packer MD5-verifies every untouched file against the stock archive.
python3 "$ROOT/ci/rpa_pack_v3.py" pack "$PROJ/game/archive.rpa" "$WORK/repl" "$WORK/pack_out"
mv "$WORK/pack_out/archive.rpa" "$PROJ/game/archive.rpa"
mv "$WORK/pack_out/movies.rpa" "$PROJ/game/movies.rpa"
cp "$WORK/pack_out/pack_manifest.json" "$WORK/pack_manifest.json" || true
rm -rf "$WORK/pack_out" "$WORK/repl"
ls -la "$PROJ/game/"*.rpa
df -h . || true

# ---------------------------------------------------------------- Ren'Py SDK + renios
cd "$WORK"
curl -sL -o sdk.zip https://www.renpy.org/dl/8.4.1/renpy-8.4.1-sdk.zip
curl -sL -o renios.zip https://www.renpy.org/dl/8.4.1/renpy-8.4.1-renios.zip
unzip -q sdk.zip
curl -sL -o rapt.zip https://www.renpy.org/dl/8.4.1/renpy-8.4.1-rapt.zip
unzip -q rapt.zip -d renpy-8.4.1-sdk
unzip -q renios.zip -d renpy-8.4.1-sdk
rm -f sdk.zip renios.zip rapt.zip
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
zip -qry "$WORK/xxxFiles_v4.ipa" Payload
cd "$WORK"
ls -la "$WORK/xxxFiles_v4.ipa"

# Hard size gate: the whole point of v3. Fail BEFORE uploading a dud.
IPA_SZ=$(stat -f %z "$WORK/xxxFiles_v4.ipa" 2>/dev/null || stat -c %s "$WORK/xxxFiles_v4.ipa")
echo "IPA size: $IPA_SZ"
if [ "$IPA_SZ" -ge 4200000000 ]; then
  echo "IPA TOO BIG: $IPA_SZ >= 4,200,000,000"; exit 1
fi
unzip -l "$WORK/xxxFiles_v4.ipa" | head -20

# ---------------------------------------------------------------- upload to GoFile
RESP="$(curl -s -F "file=@$WORK/xxxFiles_v4.ipa" https://upload.gofile.io/uploadfile)"
echo "GOFILE RESPONSE: $RESP"
python3 - "$RESP" "$WORK/xxxFiles_v4.ipa" "$WORK" <<'PY'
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
