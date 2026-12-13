# Hermes for Termux

This repository packages [Hermes Agent](https://github.com/NousResearch/hermes-agent)
for native **Termux aarch64**. Phones install a prepared Debian package; the C and
Rust dependencies are built and checked on native ARM GitHub Actions runners.

> **Hermes v1.0.3 for Termux aarch64.** This is an independent contributor
> distribution, not the upstream canary feed. Check the
> [immutable release](https://github.com/adybag14-cyber/termux-hermes/releases/tag/hermes-agent-termux-1.0.3-20261213.1)
> for publication. The signed APT index is updated separately. Do not install
> from a preview branch or assume a build artifact is an APT release.

## Install or recover

Run this in Termux:

```bash
curl -fsSL --retry 6 --retry-all-errors https://raw.githubusercontent.com/adybag14-cyber/termux-hermes/main/install.sh | bash
```

The installer checks the signed package repository, downloads the reviewed
immutable package with resumable transfers, verifies its SHA-256, and repairs an
interrupted installation. It preserves `~/.hermes`, migrates existing
configuration, retains the established 8,192-token output cap, and restarts the
gateway. Set `HERMES_RECOVERY_MAX_TOKENS` to choose a different positive cap.

The current package bundles its own Python and native libraries under
`$PREFIX/lib/hermes-agent`. It can coexist with an existing Termux Python 3.13
or 3.14 installation. There is no need to replace the system Python to run Hermes.

For an installation already using the signed repository:

```bash
pkg update
pkg upgrade hermes-agent
```

Hermes remains owned by APT. `hermes update` explains that updates use
`pkg upgrade hermes-agent` and exits with status 2.

## Package and source

The reviewed release inputs are in [manifest/release.json](manifest/release.json).

| Item | Target |
| --- | --- |
| Hermes | [v1.0.3](https://github.com/NousResearch/hermes-agent/releases/tag/v1.0.3) |
| Exact source | `0d1146454c1f98757ec420f14ab480c29dc8367e` |
| Debian package | `hermes-agent_1.0.3-1_aarch64.deb` |
| Package SHA-256 | `d6bfc48dbe3e1f16b238ac11d2752cd58d32859ee1ad2c02cef6ccc40e66612a` |
| Architecture | aarch64 / arm64-v8a |
| Python | Bundled Termux CPython 3.14.6 |
| Wheel ABI and platform | `cp314`, `android_24_arm64_v8a` |
| Feature profile | Hermes `termux`: Telegram, cron, MCP and ACP |
| Build userspace | `termux/termux-docker@sha256:c14ffb703abf44f2d3bf7fdffdcc50df7d1454d09c705be190e0342a0b47f303` |

The v1.0.3 package uses the upstream PM runtime and builds the Node terminal
interface. It includes Python, Node, npm, uv, FFmpeg, ripgrep, runtime shared
libraries, the application source and its native dependency environment.
The Python 3.13 wheelhouse from Hermes 0.20.6 is not used for this release.

The package layout is:

- `lib/hermes-agent/app`: application source and release stamp.
- `lib/hermes-agent/venv`: application dependency environment.
- `lib/hermes-agent/pm-runtime`: isolated package-manager environment.
- `lib/hermes-agent/tools`: bundled tool binaries.
- `lib/hermes-agent/runtime-libs`: the verified native library closure.
- `lib/hermes-agent/bin`: generated launchers; Termux's `bin` directory links to them.

The release stamp records the upstream tag and commit, `apt-termux`
distribution, and external update ownership. The separate package revision
`-1` follows the upstream Termux builder's Debian version format.

## Signed APT repository

Enable the contributor-operated repository once if you prefer to use APT directly:

```bash
curl -fsSL --retry 6 --retry-all-errors https://raw.githubusercontent.com/adybag14-cyber/termux-python/main/scripts/setup_apt_repo.sh | bash
pkg install hermes-agent
```

Repository signing fingerprint:

```text
EAD24A2124EFA7393A78B7B14699F966313F7A6B
```

The existing publisher imports verified, non-prerelease GitHub release assets,
checks their package metadata and GitHub SHA-256 digest, then publishes a signed
APT snapshot. Candidate Actions artifacts do not enter that feed. Published
releases and their assets are immutable.

This is an independent contributor distribution. The application comes from the
identified NousResearch release; the packaging adaptations and validation
evidence are maintained here.

## Build and release

[Build native Hermes Termux package](.github/workflows/build-hermes-package.yml)
uses the exact reviewed source and applies the checked patches in
[patches](patches). The build retains the full Termux feature profile and upgrades
the rolling build container before installing current build tools.

The workflow:

1. Confirms that the stable upstream tag resolves to the exact recorded commit.
   Rejects checkout drift, changed dependency locks and incomplete patch sets
   before applying any adaptation.
2. Provisions the locked host toolchain through upstream PM.
3. Stages digest-verified bionic tools and runtime libraries. Upstream's public,
   content-addressed mirror supplies archived inputs removed from Termux's rolling pool.
4. Exports the frozen upstream dependency graph for the Termux profile.
   Selects Android source builds from the locked wheel tags, not a live PyPI
   availability probe. SDists use SHA-256 or the exact admitted Git commit.
   Portable wheels and the setuptools 84.1.0 build dependency are hash-checked.
5. Builds native wheels with the bundled target Python inside the pinned aarch64
   Termux userspace, then performs a complete offline dependency installation and
   native import checks.
6. Builds the terminal UI and assembles the canonical PM-based Debian bundle.
7. Installs the actual package into a fresh pinned container with networking
   disabled and checks CLI, ACP, native extensions, PM integrity, Node/npm,
   ripgrep, FFmpeg and the terminal UI's setup screen.
8. Checks the immutable 0.22.2-1 package digest and upgrades it in another
   offline, unprivileged container. Checks existing user state, launcher ownership,
   all four profile extras and the APT update contract. The older 3.13 migration
   remains a separate test in scripts/check_bundle_upgrade.sh.
9. Records the package and dependency provenance and uploads the
   `hermes-agent-termux-aarch64` candidate artifact.

This workflow creates a candidate without publishing it. Run it manually with:

```bash
gh workflow run build-hermes-package.yml --ref <reviewed-build-branch>
```

After it succeeds, review and merge the packaging and release workflow changes.
Keep the public installer's existing release pins until the new asset is published.
Record the candidate's checksum, package version and immutable release URL in
`install.sh` on a reviewed release branch. Dispatch
[Publish verified Hermes Termux candidate](.github/workflows/publish-hermes-package.yml)
on that branch with the successful build's run ID and the new release tag:

```bash
gh workflow run publish-hermes-package.yml --ref <reviewed-release-branch> \
  -f build_run_id=<successful-native-run-id> \
  -f release_tag=<new-release-tag>
```

Promotion downloads that exact candidate without rebuilding it. It verifies the
successful run, package identity, upstream pins, checksums and installer pins;
reruns the existing-package upgrade; and tests the checked-in streamed recovery
installer with a real interrupted HTTP transfer. It then creates a draft release,
checks every uploaded asset's GitHub digest and size, and publishes the release.
An existing tag or release is rejected. Recovery also reproduces the older
Termux base's GPG/libgcrypt incompatibility and requires the installer to repair
that dependency set while preserving the system Python.

Once publication succeeds, merge the installer pins into `main`. After the new
package appears in the signed APT repository, run the live APT smoke on that
commit. This ordering ensures the public installer points to an available asset.

Each package release includes:

- `SHA256SUMS`: checksums of the Debian package and attached evidence.
- `BUILD-METADATA.json`: actual package hash, upstream and packaging commits,
  build image, source patch hashes and runtime contract inspection.
- `WHEELHOUSE-MANIFEST.json`: wheel hashes and the complete cache input identity.
- `RESOLVED.txt`: locked versions, target markers and source references.
- `RELEASE-PINS.json`: the reviewed release target.

The separate [live APT smoke](.github/workflows/apt-hermes-smoke.yml) verifies
installation through the signed public repository and interrupted-download
recovery. Release build validation and live APT validation are separate gates.

## WSL and native validation

On x86-64 WSL, use a disposable Linux checkout and an isolated Python 3.14
environment with pytest, pip and packaging. The locked source tag and checkout
must both be present. Run these operations from the packaging repository:

    python -m pytest -q
    git clone --depth 1 --branch v1.0.3 https://github.com/NousResearch/hermes-agent.git hermes-source
    python scripts/prepare_candidate.py --apply-to hermes-source
    cd hermes-source
    python -m pm.build_env --source . --extra termux --export-requirements ../requirements.txt
    python scripts/termux/build_wheels.py --normalize ../requirements.txt uv.lock ../resolved.txt
    python scripts/termux/build_wheels.py --locked-build-set ../resolved.txt ../build_set.txt

The 1.0.3 locks yield 87 applicable requirements, including 14 source builds.
These are preflight checks. See [native acceptance and build evidence](docs/candidate-1.0.3.md).
Use the native ARM workflow above for all wheel builds, assembly and installation
tests. Do not substitute manylinux wheels, x86-64 output or a previous wheelhouse.

## Updating the target

Update the exact stable tag and commit together in `manifest/release.json`.
Refresh the five SHA-256 lock pins from the admitted commit.
Review upstream runtime, Python ABI, PM and native dependency changes before
building. Refresh and review the build patches against that source. Do not infer
the release version from the upstream development value in `pyproject.toml`;
the verified stable tag and install stamp identify the release.

After a candidate passes the native gates, update the recovery package version,
immutable asset URL and SHA-256 together. The live smoke's expected version,
partial-download fixture and cache names must change with the release. The APT
publisher keeps the newest active package, so old active-pool URLs are not
permanent fixtures; historical packages should use immutable GitHub URLs.

## Historical builds and device evidence

The [Hermes 0.20.6 / CPython 3.13 build documentation](docs/legacy-cp313.md),
`manifest/wheels.json`, and existing `audit/` files describe the earlier
release line. The legacy wheelhouse workflow and scripts remain available to
reproduce that line. They are not evidence for v1.0.3.

The new release's native container validation does not by itself certify a
particular physical phone. Device-specific evidence, when collected, must name
the Android version, Termux app and tested package checksum.
