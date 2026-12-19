#!/usr/bin/env python3
"""Install the checked-in ai-pm runtime into one project directory."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from typing import NoReturn
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evals.checks.blind import AVAILABLE, CURRENT, runtime, runtime_id  # noqa: E402
from evals.checks.core import runtime_files, check, pairs  # noqa: E402

MANIFEST = ".ai-pm-install.json"
PARTS = (".agents", "skills", "ai-pm")
ALLOWED_DIRS = {
    ".agents",
    ".agents/skills",
    ".agents/skills/ai-pm",
    ".agents/skills/ai-pm/agents",
    ".agents/skills/ai-pm/references",
    ".agents/skills/ai-pm/scripts",
}

# macOS exposes these two directories through system symlinks.  They are the
# only symlinked path prefixes that may be translated; every later component
# remains subject to the normal lexical symlink checks below.
SYSTEM_PREFIXES = {
    Path("/tmp"): Path("/private/tmp"),
    Path("/var"): Path("/private/var"),
}


def fail(message: str) -> NoReturn:
    raise SystemExit(f"error: {message}")


def digest_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def checked_runtime(group: str) -> dict[str, bytes]:
    check()
    files = runtime(group)
    if set(files) != set(runtime_files(group)):
        fail("selected runtime does not match the selected file list")
    joined = b"".join(k.encode() + b"\0" + files[k] + b"\0" for k in sorted(files))
    if runtime_id(group) != digest_bytes(joined):
        fail("selected runtime hash could not be verified")
    return files


def check_path_segments(path: Path) -> None:
    """Reject symlinks in every existing lexical component of a path."""
    current = Path(path.anchor)
    for part in path.parts[1:]:
        current /= part
        if current.is_symlink():
            fail(f"symlink path component is not allowed: {current}")


def normalize_system_prefix(path: Path) -> Path:
    """Translate only macOS's two exact system-prefix symlinks.

    Do not resolve the complete user path: doing so could silently turn a
    project or an intermediate component symlink into an allowed destination.
    The link target is checked textually and must be exactly the documented
    absolute target (or its exact ``private/...`` spelling used by macOS).
    """
    if sys.platform != "darwin":
        return path
    for logical, physical in SYSTEM_PREFIXES.items():
        if path != logical and logical not in path.parents:
            continue
        if not logical.is_symlink():
            continue
        try:
            target = os.readlink(logical)
        except OSError:
            continue
        expected_relative = f"private/{logical.name}"
        if target not in (str(physical), expected_relative):
            continue
        suffix = path.relative_to(logical)
        # Allow sibling projects but never step above the translated prefix.
        depth = 0
        for part in suffix.parts:
            depth += -1 if part == ".." else 1
            if depth < 0:
                fail("parent path component crosses a system alias")
        return physical / suffix
    return path


def absolute_project(value: str) -> Path:
    path = normalize_system_prefix(Path(value).expanduser().absolute())
    if not path.exists() or not path.is_dir():
        fail(f"project directory does not exist: {path}")
    check_path_segments(path)
    return path


def child(parent: Path, name: str, create: bool = False) -> Path:
    check_path_segments(parent)
    path = parent / name
    if path.is_symlink():
        fail(f"symlink path component is not allowed: {path}")
    if path.exists() and not path.is_dir():
        fail(f"expected a directory: {path}")
    if create and not path.exists():
        path.mkdir()
    return path


def destination(project: Path) -> Path:
    current = project
    for part in PARTS:
        current = child(current, part)
    return current


def load_manifest(path: Path) -> dict:
    if path.is_symlink() or not path.is_file():
        fail(f"missing installer manifest: {path}")
    try:
        value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs)
    except (OSError, ValueError) as exc:
        fail(f"invalid installer manifest: {exc}")
    if not isinstance(value, dict) or value.get("format") != 2 or value.get("current") not in AVAILABLE:
        fail("installer manifest is for another runtime version")
    if not isinstance(value.get("files"), dict) or set(value["files"]) != set(runtime_files(value["current"])):
        fail("installer manifest contains unexpected paths")
    if not isinstance(value.get("created_dirs"), list):
        fail("installer manifest has no directory ownership record")
    created = value["created_dirs"]
    if any(not isinstance(item, str) or item not in ALLOWED_DIRS for item in created):
        fail("installer manifest contains an unsafe directory path")
    if ".agents/skills/ai-pm/scripts" in created and value["current"] != "M6":
        fail("installer manifest contains a directory outside this version")
    if len(set(created)) != len(created):
        fail("installer manifest repeats a directory path")
    return value


def expected(files: dict[str, bytes]) -> dict[str, str]:
    return {name: digest_bytes(raw) for name, raw in files.items()}


def verify_files(dest: Path, hashes: dict[str, str]) -> None:
    check_path_segments(dest)
    for name, sha in hashes.items():
        path = dest / name
        check_path_segments(path)
        if path.is_symlink() or not path.is_file() or digest_bytes(path.read_bytes()) != sha:
            fail(f"installed file is missing or modified: {path}")


def install(project: Path, group: str) -> None:
    files = checked_runtime(group)
    hashes = expected(files)
    current = project
    created: list[str] = []
    destination_existed = False
    for part in PARTS:
        before = current / part
        part_existed = before.exists()
        if part == PARTS[-1]:
            destination_existed = part_existed
        current = child(current, part, create=True)
        if not part_existed:
            created.append(current.relative_to(project).as_posix())
    dest = current
    if destination_existed and not (dest / MANIFEST).exists() and not any(dest.iterdir()):
        fail(f"destination already exists but is empty: {dest}")
    if (dest / MANIFEST).exists() or any(dest.iterdir()):
        manifest = load_manifest(dest / MANIFEST)
        if (manifest["current"] != group or manifest["files"] != hashes or
                manifest.get("runtime_sha256") != runtime_id(group)):
            fail("existing install differs from this runtime; refusing to overwrite")
        verify_files(dest, hashes)
        print(f"already installed: {dest}")
        return
    written: list[Path] = []

    def write_new(path: Path, raw: bytes) -> None:
        # Never truncate a file created by another process.
        with path.open("xb") as stream:
            written.append(path)
            stream.write(raw)

    try:
        for name in files:
            path = dest / name
            check_path_segments(path.parent)
            if not path.parent.exists():
                path.parent.mkdir(parents=True, exist_ok=False)
                rel_parent = path.parent.relative_to(project).as_posix()
                if rel_parent not in ALLOWED_DIRS:
                    fail(f"unexpected generated directory: {path.parent}")
                created.append(rel_parent)
            if path.exists() or path.is_symlink():
                fail(f"destination file already exists: {path}")
            write_new(path, files[name])
        write_new(dest / MANIFEST, (json.dumps({
            "format": 2, "current": group, "runtime_sha256": runtime_id(group),
            "files": hashes, "created_dirs": created,
        }, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    except (Exception, SystemExit):
        for path in reversed(written):
            if path.is_file() and not path.is_symlink():
                path.unlink()
        for rel in reversed(created):
            path = project / rel
            if path.is_dir() and not path.is_symlink() and not any(path.iterdir()):
                path.rmdir()
        raise
    print(f"installed: {dest}")


def uninstall(project: Path) -> None:
    dest = destination(project)
    if not dest.exists():
        print(f"not installed: {dest}")
        return
    manifest = load_manifest(dest / MANIFEST)
    group = manifest["current"]
    hashes = expected(checked_runtime(group))
    if manifest["files"] != hashes or manifest.get("runtime_sha256") != runtime_id(group):
        fail("installer manifest does not match the selected runtime")
    verify_files(dest, hashes)
    for name in hashes:
        (dest / name).unlink()
    (dest / MANIFEST).unlink()
    for rel in reversed(manifest["created_dirs"]):
        path = project / rel
        if path.is_dir() and not path.is_symlink() and not any(path.iterdir()):
            path.rmdir()
    print(f"removed: {dest}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Install or remove ai-pm in one project")
    sub = parser.add_subparsers(dest="action", required=True)
    add = sub.add_parser("install")
    add.add_argument("project", type=absolute_project)
    add.add_argument("--group", choices=AVAILABLE, default=CURRENT)
    sub.add_parser("status").add_argument("project", type=absolute_project)
    sub.add_parser("uninstall").add_argument("project", type=absolute_project)
    args = parser.parse_args()
    if args.action == "install":
        install(args.project, args.group)
    elif args.action == "uninstall":
        uninstall(args.project)
    else:
        dest = destination(args.project)
        if not dest.exists():
            print(f"not installed: {dest}")
        else:
            manifest = load_manifest(dest / MANIFEST)
            group = manifest["current"]
            hashes = expected(checked_runtime(group))
            if manifest["files"] != hashes or manifest.get("runtime_sha256") != runtime_id(group):
                fail("installer manifest does not match the selected runtime")
            verify_files(dest, hashes)
            print(f"installed: {dest} ({group})")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, TypeError, KeyError, ValueError) as exc:
        fail(str(exc))
