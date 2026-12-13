"""Exercise candidate admission without network access or a system package install."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import pytest

from scripts import prepare_candidate as prep


def prepare(root: Path, checkout: Path) -> dict:
    (root / "manifest").mkdir(parents=True)
    (root / "patches").mkdir()
    (checkout / "pm").mkdir(parents=True)
    pins = prep.load_pins()
    for lock in prep.LOCKS:
        path = checkout / lock
        if lock == "pm/lock.json":
            path.write_text(json.dumps({"packages": {
                "termux-docker": {"version": pins["termux_image"].split("@")[1]},
            }}))
        else:
            path.write_text(f"Locked: {lock}\n")
        pins["lock_sha256"][lock] = hashlib.sha256(path.read_bytes()).hexdigest()
    (checkout / "input").write_text("one\n")
    (checkout / "more").write_text("first\n")
    run = lambda *args: subprocess.check_output(["git", "-C", str(checkout), *args], text=True)
    run("init", "-q")
    run("remote", "add", "origin", "https://github.com/NousResearch/hermes-agent.git")
    run("add", ".")
    run("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
        "-c", "commit.gpgsign=false", "commit", "-qm", "input")
    run("tag", pins["source_tag"])
    pins["source_commit"] = run("rev-parse", "HEAD").strip()
    (root / "manifest/release.json").write_text(json.dumps(pins))
    for label, name, old, new in (
        ("source-integrity", "input", "one", "two"), ("termux", "more", "first", "second"),
    ):
        (root / "patches" / f"upstream-{pins['source_tag']}-{label}.patch").write_text(
            f"--- a/{name}\n+++ b/{name}\n@@ -1 +1 @@\n-{old}\n+{new}\n"
        )
    return pins


def test_candidate_pins_and_complete_patch_set():
    pins = prep.load_pins()
    assert pins["source_tag"] == "v1.0.3"
    assert pins["package_version"] == "1.0.3-1"
    assert pins["source_commit"] == "0d1146454c1f98757ec420f14ab480c29dc8367e"
    assert len(prep.adapters()) == 2


def test_clean_checkout_applies_exact_adapters_once(tmp_path):
    root, checkout = tmp_path / "release", tmp_path / "checkout"
    prepare(root, checkout)
    prep.apply_adapters(checkout, root)
    assert (checkout / "input").read_text() == "two\n"
    assert (checkout / "more").read_text() == "second\n"
    with pytest.raises(ValueError, match="dirty"):
        prep.apply_adapters(checkout, root)


def test_bad_patch_does_not_leave_half_patched_checkout(tmp_path):
    root, checkout = tmp_path / "release", tmp_path / "checkout"
    prepare(root, checkout)
    patch = prep.adapters(root)[1]
    patch.write_text(patch.read_text().replace("-first", "-wrong-base"))
    with pytest.raises(subprocess.CalledProcessError):
        prep.apply_adapters(checkout, root)
    assert (checkout / "input").read_text() == "one\n"


@pytest.mark.parametrize(("field", "value"), [
    ("source_tag", "v1.0.3-canary"), ("source_commit", "a" * 40),
    ("source_repository", "wrong/name"), ("package_version", "1.0.1-1"),
    ("feature_profile", "acp"), ("python_abi", "cp313"), ("termux_image", "termux:latest"),
])
def test_wrong_candidate_identity_never_mutates_checkout(tmp_path, field, value):
    root, checkout = tmp_path / "release", tmp_path / "checkout"
    pins = prepare(root, checkout)
    pins[field] = value
    (root / "manifest/release.json").write_text(json.dumps(pins))
    with pytest.raises(ValueError):
        prep.apply_adapters(checkout, root)
    assert (checkout / "input").read_text() == "one\n"


def test_missing_extra_patch_or_changed_lock_is_rejected(tmp_path):
    root, checkout = tmp_path / "release", tmp_path / "checkout"
    pins = prepare(root, checkout)
    patch = prep.adapters(root)[0]
    extra = root / "patches" / ("upstream-" + pins["source_tag"] + "-unexpected.patch")
    shutil.copyfile(patch, extra)
    with pytest.raises(ValueError, match="patch set"):
        prep.adapters(root)
    extra.unlink()
    pins["lock_sha256"]["pm/uv.lock"] = "f" * 64
    (root / "manifest/release.json").write_text(json.dumps(pins))
    with pytest.raises(ValueError, match="Unexpected release lock"):
        prep.apply_adapters(checkout, root)
    patch.unlink()
    with pytest.raises(ValueError, match="patch set"):
        prep.adapters(root)


def test_dist_upgrade_cannot_switch_build_index_to_an_unindexed_mirror(tmp_path):
    """Replay the APT 2.8.4 --force-confnew incident, using no APT installation."""
    import os

    if not shutil.which("bash"):
        pytest.skip("Bash is required for the container recipe")
    patch = prep.adapters()[1].read_text()
    added = "\n".join(line[1:] for line in patch.splitlines()
                      if line.startswith("+") and not line.startswith("+++"))
    recipe = added[added.index("refresh_build_index() {"):].split("install -y libc++", 1)[0]
    recipe = recipe[:recipe.index("\n", recipe.index('refresh_build_index || fail "post-upgrade'))]
    assert recipe.count("refresh_build_index || fail") == 2
    assert recipe.index('initial signed') < recipe.index('dist-upgrade') < recipe.index('post-upgrade')
    assert "APT::Update::Error-Mode=any" in recipe and "--allow-unauthenticated" not in recipe
    prefix = tmp_path / "prefix"
    (prefix / "etc/apt/sources.list.d").mkdir(parents=True)
    # Handle the whole transaction in Bash functions. Never invoke system APT.
    stub = r"""
set -eu
fail() { echo "$1" >&2; exit 1; }
env() {
    test "$1 $2 $3" = '-u LD_LIBRARY_PATH apt-get'
    case "$*" in
        *" dist-upgrade "*)
            echo 'deb https://packages-cf.termux.dev/apt/termux-main/ stable main' > "$PREFIX/etc/apt/sources.list"
            ;;
        *" update")
            cat "$PREFIX/etc/apt/sources.list"
            ;;
        *) exit 2 ;;
    esac
}
"""
    checked = subprocess.run(["bash", "-c", stub + "\n" + recipe], capture_output=True,
                             text=True, env={**os.environ, "PREFIX": str(prefix)}, check=True)
    assert checked.stdout.splitlines() == [
        "deb https://packages.termux.dev/apt/termux-main stable main",
    ] * 2


@pytest.mark.parametrize("name", ("check_bundle_upgrade.sh", "check_live_apt.sh"))
def test_upgrade_smokes_refresh_the_signed_origin(tmp_path: Path, name: str) -> None:
    """Exercise the fixture bootstrap only, with a stub rather than host APT."""
    source = (Path(__file__).resolve().parents[1] / "scripts" / name).read_text()
    start = source.index("refresh_test_index() {")
    end = source.index("\n", source.index("refresh_test_index", source.index("dist-upgrade -y", start)))
    recipe = source[start:end]
    assert "APT::Update::Error-Mode=any update" in recipe
    assert "--allow-unauthenticated" not in recipe
    (tmp_path / "etc/apt").mkdir(parents=True)
    stub = r"""
set -eu
PREFIX="$1"
apt-get() {
    case "$*" in
        *" dist-upgrade "*) echo "replaced" > "$PREFIX/etc/apt/sources.list" ;;
        *" update") cat "$PREFIX/etc/apt/sources.list" ;;
        *) exit 2 ;;
    esac
}
"""
    checked = subprocess.run(["bash", "-c", stub + "\n" + recipe, "fixture", str(tmp_path)],
                             check=True, text=True, capture_output=True)
    assert checked.stdout.splitlines() == [
        "deb https://packages.termux.dev/apt/termux-main stable main",
    ] * 2
