#!/usr/bin/env bash
# Exercise the existing, immutable 0.22.2 bundle -> this candidate with no
# network in the container. check_bundle_upgrade.sh covers the older 3.13 path.
set -Eeuo pipefail

if [[ "$#" == 2 && "$1" == --in-container ]]; then
  # This mode is for the ephemeral rootfs only; never install on a caller's phone.
  [[ -f /.dockerenv && -f /upgrade/prior.deb && -f /upgrade/current.deb ]]
  [[ "$(id -u)" == 1000 && "$PREFIX" == /data/data/com.termux/files/usr ]]
  export HERMES_DISABLE_LAZY_INSTALLS=1
  mkdir -p "$PREFIX/tmp" "$HOME/.hermes"
  install_bundle() {
    dpkg --force-not-root --force-script-chrootless --install "$1"
    test "$(dpkg-query -W -f='${Version}' hermes-agent)" = "$2"
    test "$(dpkg-query -W -f='${db:Status-Status}' hermes-agent)" = installed
    test -z "$(dpkg --audit)"
    for command in hermes hermes-agent hermes-acp; do
      test -x "$PREFIX/bin/$command"
      test "$(readlink "$PREFIX/bin/$command")" = "../lib/hermes-agent/bin/$command"
      dpkg-query -S "$PREFIX/lib/hermes-agent/bin/$command" | grep -F 'hermes-agent:'
    done
  }

  install_bundle /upgrade/prior.deb 0.22.2-1
  hermes --version
  hermes config set model.max_tokens 65536
  printf '%s\n' 'UPGRADE_SENTINEL=preserve-me' > "$HOME/.hermes/.env"
  mkdir -p "$HOME/.hermes/hermes-agent/.git"
  : > "$HOME/.hermes/hermes-agent/.git/index.lock"
  before="$(sha256sum "$HOME/.hermes/.env" "$HOME/.hermes/config.yaml")"
  install_bundle /upgrade/current.deb "$2"
  test "$before" = "$(sha256sum "$HOME/.hermes/.env" "$HOME/.hermes/config.yaml")"
  test -e "$HOME/.hermes/hermes-agent/.git/index.lock"
  hermes --version
  hermes chat --help >/dev/null
  hermes-acp --check
  test "$(hermes config get model.max_tokens --json)" = 65536
  if hermes update > "$PREFIX/tmp/upgrade-refusal.log" 2>&1; then
    echo 'APT-owned installation unexpectedly self-updated' >&2
    exit 1
  else
    test "$?" = 2
  fi
  grep -F 'pkg upgrade hermes-agent' "$PREFIX/tmp/upgrade-refusal.log"

  root="$PREFIX/lib/hermes-agent"
  env LD_LIBRARY_PATH="$root/tools/python$PREFIX/lib:$root/tools/node$PREFIX/lib:$root/tools/ffmpeg$PREFIX/lib:$root/runtime-libs/lib:$PREFIX/lib" \
    PYTHONPATH="$root/app" HERMES_RUNTIME_DIR="$root/tools" "$root/venv/bin/python" -B - <<'PY'
from importlib import import_module
import platform
import sys
import pm
from pm.features import read_features
from hermes_cli.config import detect_install_method
assert detect_install_method() == "apt"
assert (sys.version_info[:2], sys.platform, platform.machine()) == ((3, 14), "android", "aarch64")
for module in ("telegram", "croniter", "mcp", "acp", "rpds.rpds", "pydantic_core",
               "_pillow_heif", "cryptography", "watchfiles", "resvg_py", "jiter"):
    import_module(module)
assert read_features() == ["acp", "cron", "mcp", "telegram", "termux"]
issues = pm.check()
assert not issues, issues
PY
  printf 'CURRENT_BUNDLE_UPGRADE_OK 0.22.2-1 -> %s\n' "$2"
  exit 0
fi

[[ $# == 2 ]] || { echo "Usage: TERMUX_IMAGE=... $0 CANDIDATE.deb VERSION" >&2; exit 2; }
[[ "$(uname -m)" =~ ^(aarch64|arm64)$ ]]
[[ "${TERMUX_IMAGE:-}" =~ ^termux/termux-docker@sha256:[a-f0-9]{64}$ ]]
candidate="$(realpath "$1")"
test "$(dpkg-deb -f "$candidate" Package)" = hermes-agent
test "$(dpkg-deb -f "$candidate" Architecture)" = aarch64
test "$(dpkg-deb -f "$candidate" Version)" = "$2"
dpkg --compare-versions "$2" gt 0.22.2-1
scratch="$(mktemp -d)"
trap 'rm -f -- "$scratch/prior.deb"; rmdir "$scratch"' EXIT
curl -fsSL --proto '=https' --proto-redir '=https' --retry 5 --retry-all-errors \
  --max-filesize 174552292 -o "$scratch/prior.deb" \
  https://github.com/adybag14-cyber/termux-hermes/releases/download/hermes-agent-termux-0.22.2-20261016.1/hermes-agent_0.22.2-1_aarch64.deb
printf '%s  %s\n' deb163351554ca03f7104f91a50f4f8dc4d9247ce0cf5f2cca2608be3b319add \
  "$scratch/prior.deb" | sha256sum -c -
chmod a+r "$scratch/prior.deb"
docker run --rm --platform linux/arm64 --network none --user 1000:1000 \
  -v "$scratch/prior.deb:/upgrade/prior.deb:ro" \
  -v "$candidate:/upgrade/current.deb:ro" \
  -v "$(realpath "$0"):/upgrade/check.sh:ro" \
  "$TERMUX_IMAGE" bash /upgrade/check.sh --in-container "$2"
