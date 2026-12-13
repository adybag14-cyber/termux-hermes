# 1.0.3-1 candidate evidence

This is a contributor build of [Hermes Agent v1.0.3](https://github.com/NousResearch/hermes-agent/tree/0d1146454c1f98757ec420f14ab480c29dc8367e),
not an official stable Android release. No live feed, installer pin, or device
installation is implied. The target is Termux aarch64 with the standard prefix.

## WSL preflight, 2026-12-13

* The previous 0.22.2 adapter set failed to apply at the pure-wheel fetch in
  build_wheels.py. The upstream build backend is now setuptools 84.1.0.
  Both updated adapters applied to a clean verified checkout. The old adapters
  are retained only for the 0.22.2 tag.
* The frozen **termux** profile retains Telegram, cron, MCP and ACP. The upstream
  builder's ACP-only selection is not the target for this package. The exported
  file contained 102 marker rows; only 87 were admitted on Android. All 73
  portable wheels plus the build backend downloaded with required hashes.
  Source builds: cffi, cryptography, firecrawl-anydoc, httptools, jiter,
  markupsafe, pillow, pillow-heif, psutil, pydantic-core, resvg-py, rpds-py,
  tornado and watchfiles. Android selects psutil 8.0.0 at commit
  380bd2b59c67b0e1b04bbf3a90b11744f4f96644, not the desktop 7.2.2 wheel.
* PM staged all six target tools plus 84 runtime-library packages (269 shared
  library entries). The pinned rootfs and staged tools were mounted read-only
  in a network-isolated QEMU user-mode test. The target CPython 3.14.6 reported
  sys.platform=android, platform.system()=Android and android-24-arm64_v8a.
  SSL, SQLite, ctypes and compression imports passed. Node --version returned
  v26.4.0, uv 0.12.23 and ripgrep 15.2.0 ran, and FFmpeg emitted exactly 3,200
  bytes of 0.1-second 16-kHz mono 16-bit PCM. These are component checks, not
  a full Node application run, a phone test or an installed candidate.
* The terminal UI built with locked host Node 26.12.1 / pnpm 12.15.0.
  Host tool versions differ from Android artifacts by design. The previous
  signed-feed bundle was checked separately against the published SHA-256,
  Debian identity, all three launchers and its five enabled feature labels.

| Output | SHA-256 |
| --- | --- |
| Normalized dependency graph | 0b143593276c87ed9750ec09a75175027fbd3fb2b026346654daee7a995618fb |
| Android build set | 9cd6ce0bcc02f16535f515d0260445475e4eb095fc7b2773b0659624ade441e2 |
| Host terminal UI entry.js | 7669a73268e433b25f2f165e1946474177eb27a4388585181a78a97192e089e4 |

## Native acceptance

The [candidate workflow](../.github/workflows/build-hermes-package.yml) runs
on a native ARM64 worker. It must prove the complete offline wheel install,
fresh package installation, reinstall, update refusal, terminal setup screen,
and an upgrade of 0.22.2-1 with existing configuration. Running the WSL
preflight alone cannot prove these. The packaging branch does not publish.
