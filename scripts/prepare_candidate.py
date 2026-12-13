#!/usr/bin/env python3
"""Admit the exact reviewed upstream checkout and its complete adaptation set."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "NousResearch/hermes-agent"
LOCKS = {"pm/lock.json", "pm/termux_runtime_libs.json", "pm/uv.lock", "uv.lock", "pnpm-lock.yaml"}
PATCH_ORDER = ("source-integrity", "termux")


def load_pins(root: Path = ROOT) -> dict:
    pins = json.loads((root / "manifest/release.json").read_text(encoding="utf-8"))
    tag = pins["source_tag"]
    if (pins["source_repository"] != SOURCE or pins["schema_version"] != 1
            or not re.fullmatch(r"v\d+\.\d+\.\d+", tag)
            or not re.fullmatch("[0-9a-f]{40}", pins["source_commit"])
            or pins["source_commit"] == "0" * 40
            or pins["package_version"] != tag[1:] + "-1"
            or pins["feature_profile"] != "termux" or pins["python_abi"] != "cp314"
            or pins["platform_tag"] != "android_24_arm64_v8a"
            or not re.fullmatch(r"termux/termux-docker@sha256:[0-9a-f]{64}", pins["termux_image"])):
        raise ValueError("Unexpected stable Hermes/Termux release identity")
    if (set(pins["lock_sha256"]) != LOCKS
            or any(not re.fullmatch(r"[0-9a-f]{64}", digest)
                   for digest in pins["lock_sha256"].values())):
        raise ValueError("Missing or malformed digest for source locks")
    return pins


def adapters(root: Path = ROOT) -> list[Path]:
    pins = load_pins(root)
    pattern = "upstream-" + pins["source_tag"] + "-"
    paths = [root / "patches" / (pattern + name + ".patch") for name in PATCH_ORDER]
    if set(paths) != set((root / "patches").glob(pattern + "*.patch")):
        raise ValueError("Incomplete or unexpected patch set for the candidate")
    if any(p.is_symlink() or not p.is_file() or not p.stat().st_size for p in paths):
        raise ValueError("Each candidate patch must be a nonempty regular file")
    return paths


def verify_checkout(repo: Path, root: Path = ROOT) -> None:
    pins = load_pins(root)

    def git(*args: str) -> str:
        return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()

    if Path(git("rev-parse", "--show-toplevel")).resolve() != repo.resolve():
        raise ValueError("Expected an upstream checkout root")
    if not re.fullmatch(r"https://github\.com/NousResearch/hermes-agent(?:\.git)?/?",
                        git("remote", "get-url", "origin")):
        raise ValueError("Expected the official Hermes HTTPS origin")
    expected = pins["source_commit"]
    if (git("rev-parse", "HEAD") != expected
            or git("rev-parse", "refs/tags/" + pins["source_tag"] + "^{commit}") != expected):
        raise ValueError("Both the stable tag and checkout must match the admitted SHA")
    if git("status", "--porcelain", "--untracked-files=normal"):
        raise ValueError("Refusing to modify a dirty upstream checkout")
    for name, expected_hash in pins["lock_sha256"].items():
        if (repo / name).is_symlink() or hashlib.sha256((repo / name).read_bytes()).hexdigest() != expected_hash:
            raise ValueError(f"Unexpected release lock: {name}")
    lock = json.loads((repo / "pm/lock.json").read_text(encoding="utf-8"))
    if "termux/termux-docker@" + lock["packages"]["termux-docker"]["version"] != pins["termux_image"]:
        raise ValueError("Builder image differs from the locked upstream image")


def apply_adapters(repo: Path, root: Path = ROOT) -> None:
    verify_checkout(repo, root)
    # Git evaluates all patches in order in one application. A rejected hunk
    # leaves the worktree alone rather than a partially patched release.
    patch_paths = [str(p.resolve()) for p in adapters(root)]
    for mode in (["--check"], []):
        subprocess.run(["git", "-C", str(repo), "apply", *mode, *patch_paths], check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_mutually_exclusive_group(required=True)
    commands.add_argument("--apply-to", type=Path, metavar="CLEAN_UPSTREAM_CHECKOUT")
    commands.add_argument("--list-patches", action="store_true")
    commands.add_argument("--github-env", type=Path)
    args = parser.parse_args()
    pins = load_pins()
    if args.list_patches:
        for path in adapters():
            print(path)
    elif args.github_env:
        with args.github_env.open("a", encoding="utf-8") as env:
            for name, key in (("HERMES_COMMIT", "source_commit"), ("HERMES_TAG", "source_tag"),
                              ("PACKAGE_VERSION", "package_version"), ("TERMUX_IMAGE", "termux_image")):
                print(f"{name}={pins[key]}", file=env)
    else:
        apply_adapters(args.apply_to)


if __name__ == "__main__":
    main()
