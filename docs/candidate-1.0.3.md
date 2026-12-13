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

[Native ARM64 run 49139839137](https://github.com/adybag14-cyber/termux-hermes/actions/runs/49139839137)
passed for packaging commit `8cbdb1584fedb7d9097b18677b074d89fba3d154`
on 2026-12-13. It used upstream `0d1146454c1f98757ec420f14ab480c29dc8367e`
and the two checked v1.0.3 adapters. This tested the offline wheel install,
fresh package installation, reinstall, APT update refusal, terminal setup
screen and a real 0.22.2-1 upgrade with preserved configuration, environment,
legacy lock and launcher ownership. The checks ran in pinned Termux containers,
not on a physical handset.

* [Temporary Actions ZIP](https://github.com/adybag14-cyber/termux-hermes/actions/runs/49139839137/artifacts/16687892569)
  (scheduled expiry 2027-03-13 17:20:56 UTC): 203,297,227 bytes,
  `acd027cadbfe6b28009db4660c7cf2eeda62f628122ca17c92d26ad0c8e581c1`.
* Inner package `hermes-agent_1.0.3-1_aarch64.deb`: 203,253,344 bytes,
  `d6bfc48dbe3e1f16b238ac11d2752cd58d32859ee1ad2c02cef6ccc40e66612a`.
  This is the digest to compare with the installer and signed repository.
* A second WSL assembly reused native build products. The two extracted
  packages had the same 43,983 runtime entries, types, modes and symlink targets.
  Three regular files differed in builder/tool provenance. Network-isolated
  QEMU checks of both target Python environments passed; only the exact native
  Actions package above is admitted for promotion.

The [promotion gate](../.github/workflows/publish-hermes-package.yml) also
requires the earlier system-Python upgrade and a recovery using a seeded
partial HTTP download, followed by verification of the draft asset digests.
The [live feed gate](../.github/workflows/apt-hermes-smoke.yml) is separate.

## Signed index refresh

[The initial native run](https://github.com/adybag14-cyber/termux-hermes/actions/runs/49139202363)
staged the runtime successfully. In the disposable ARM image, the rolling
upgrade then installed APT 2.8.4. Its packaged sources.list selected
packages-cf.termux.dev instead of the host indexed before the upgrade;
consequently the toolchain was unavailable. The builder now reapplies the
official source and refreshes its signed index after the upgrade as well.

The Termux stable InRelease dated 13 December 2026 15:31:54 UTC verified
against the pinned image keyring (CC72CF8BA7DBFA0182877D045A897D96E57CF20C).
Its aarch64 Packages SHA-256 was
6be708179626b9d57da9df5db386b72e2726dc1494ba9c7e7b628ae60c9eedf5.
All 33 requested packages were present. The signed index selected APT
2.8.4, clang 21.1.8-3, rust 1.100.1, cmake 4.5.1 and libc++ 30. Inspecting
APT's verified archive (1aab993d4ed74e4dda5e152ca2db99b3818a4298f763003d9999117eafb78815)
confirmed the source change. These are observations, not pins for a rolling mirror.
