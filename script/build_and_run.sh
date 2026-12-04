#!/usr/bin/env bash
set -euo pipefail
RESEAU_SOURCE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export RESEAU_BUILD_ROOT="${RESEAU_BUILD_ROOT:-$HOME/Library/Caches/ReseauMaisonApp/desktop-build}"
MODE="${1:-run}"
if [[ "$(uname -s)" != Darwin ]]; then
  echo "Use script/build_windows.ps1 on Windows." >&2; exit 2
fi
APP="$RESEAU_BUILD_ROOT/release/mac-$(uname -m | sed 's/x86_64/x64/')/Reseau maison Local.app"
python3 - "$APP" <<'PY'
import os,signal,subprocess,sys
prefix=sys.argv[1]+'/Contents/MacOS/'
for line in subprocess.check_output(['ps','-axo','pid=,command='],text=True).splitlines():
 parts=line.strip().split(None,1)
 if len(parts)==2 and parts[1].startswith(prefix):
  try:os.kill(int(parts[0]),signal.SIGTERM)
  except ProcessLookupError:pass
PY
python3 "$RESEAU_SOURCE/build.py"
if [[ ! -f "$RESEAU_BUILD_ROOT/runtime/mac/Python.framework/Versions/3.15/bin/python3.15" ]]; then
  python3 "$RESEAU_SOURCE/script/prepare_runtime.py" --platform mac
fi
python3 "$RESEAU_SOURCE/script/prepare_build.py"
cd "$RESEAU_BUILD_ROOT"
case "$(uname -m)" in arm64) ARCH=arm64;; *) ARCH=x64;; esac
./node_modules/.bin/electron-builder --mac --"$ARCH" --dir --publish never
/usr/bin/codesign --force --deep --sign - --entitlements "$RESEAU_SOURCE/desktop/entitlements.mac.plist" "$APP"
/usr/bin/codesign --verify --deep --strict "$APP"
if [[ "$MODE" == --build ]]; then exit 0; fi
OPEN_ARGS=()
if [[ -n "${RESEAU_QA_STATE:-}" ]]; then OPEN_ARGS=(--args --qa-state "$RESEAU_QA_STATE"); fi
case "$MODE" in
 run|--verify) /usr/bin/open -n "$APP" "${OPEN_ARGS[@]}";;
 --debug) /usr/bin/lldb -- "$APP/Contents/MacOS/Reseau maison Local";;
 --logs|--telemetry) /usr/bin/open -n "$APP" "${OPEN_ARGS[@]}"; /usr/bin/log stream --info --style compact --predicate 'process == "Réseau maison Local"';;
 *) echo "Usage: $0 [run|--build|--verify|--debug|--logs|--telemetry]" >&2; exit 2;;
esac
if [[ "$MODE" == --verify ]]; then
  sleep 3
  python3 - "$APP" <<'PY'
import subprocess,sys
assert sys.argv[1]+'/Contents/MacOS/' in subprocess.check_output(['ps','-axo','command='],text=True), 'Application did not start'
print('PASS native application process running')
PY
fi
