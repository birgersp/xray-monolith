#!/usr/bin/env python3
"""Set up an alternate engine and launch it through stalker-gamma-linux."""

import argparse
from datetime import datetime
import filecmp
import fcntl
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile

NOVEMBER_BUILD = "engine-c-2026.11.27"


def check_game_closed():
    pattern = re.compile(
        r"(?:^|[\\/])(?:modorganizer|anomalylauncher|anomalydx\w+(?:-[a-z0-9][a-z0-9_-]*)?|verifieddx11)\.exe$",
        re.IGNORECASE,
    )
    for path in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            args = os.fsdecode(path.read_bytes()).split("\0")
        except OSError:
            continue
        candidates = args[:1]
        if re.search(r"(?:^|/)wine(?:64|-preloader|64-preloader)?$", args[0]):
            candidates = args[:2]
        if any(pattern.search(arg.strip('"')) for arg in candidates):
            raise ValueError("Close Anomaly and Mod Organizer 2 before running this script.")


def mo2_config(original, entry, binary, fsgame):
    section = re.search(
        rb"^\[customExecutables\](\r?\n)(.*?)(?=^\[|\Z)", original, re.M | re.S
    )
    if not section:
        raise ValueError("ModOrganizer.ini has no customExecutables section.")
    newline, body = section.groups()
    count_match = re.search(rb"^size=(\d+)\r?$", body, re.M)
    if not count_match:
        raise ValueError("MO2's executable count is missing.")
    entries = {}
    for index, key, value in re.findall(rb"^(\d+)\\([^=\r\n]+)=([^\r\n]*)", body, re.M):
        entries.setdefault(int(index), {})[key] = value
    count = int(count_match[1])
    if set(entries) != set(range(1, count + 1)):
        raise ValueError("MO2's executable count does not match its entries.")

    original_entries = [row for row in entries.values() if row.get(b"title") == b"Anomaly (DX11)"]
    if len(original_entries) != 1:
        raise ValueError("Expected one original Anomaly (DX11) entry in MO2.")
    clone = original_entries[0].copy()
    clone[b"binary"], replaced = re.subn(
        rb"(?<=[\\/])AnomalyDX11\.exe$", binary.encode(), clone.get(b"binary", b""), flags=re.I
    )
    if not replaced or not clone.get(b"workingDirectory"):
        raise ValueError("The original MO2 entry has unexpected binary or Start in settings.")
    arguments = clone.get(b"arguments", b"")
    if re.search(rb"(?:^|\s)-fsltx(?:\s|$)", arguments, re.I):
        raise ValueError("The original MO2 entry already uses a custom filesystem config.")
    clone[b"arguments"] = (arguments + b" -fsltx " + fsgame.encode()).strip()
    clone[b"title"] = entry.encode()

    for row in entries.values():
        if row.get(b"title") == clone[b"title"] or row.get(b"binary", b"").lower().endswith(binary.lower().encode()):
            if all(row.get(key) == clone[key] for key in (b"title", b"binary", b"arguments", b"workingDirectory")):
                return original
            raise ValueError(f"{entry} exists with different launch settings.")
    body = body[:count_match.start(1)] + str(count + 1).encode() + body[count_match.end(1):]
    end = len(body.rstrip(b"\r\n"))
    prefix = str(count + 1).encode() + b"\\"
    rows = newline.join(prefix + key + b"=" + value for key, value in clone.items())
    return original[:section.start(2)] + body[:end] + newline + rows + body[end:] + original[section.end(2):]


def setup(root, engine, variant, entry, dry_run, package=None, update_existing=False):
    game = root / "anomaly"
    appdata = game / "appdata"
    ini = root / "gamma" / "ModOrganizer.ini"
    suffix = f"engine-{variant.lower()}"
    saves = game / f"appdata-{suffix}"
    fsgame = game / f"fsgame-{suffix}.ltx"
    binary = game / "bin" / f"AnomalyDX11-{variant}.exe"
    targets = [saves, fsgame, binary]
    if not (appdata / "savedgames").is_dir() or not (game / "bin" / "AnomalyDX11.exe").is_file():
        raise ValueError("Could not find the original DX11 engine and saves under " + str(game))
    with engine.open("rb") as handle:
        if handle.read(2) != b"MZ":
            raise ValueError(f"The Engine {variant} file is not a Windows executable.")
    filesystem, count = re.subn(
        rb"(?m)^(\$app_data_root\$[^\r\n|]*\|[^\r\n|]*\|[^\r\n|]*\|[ \t]*)appdata(\\[ \t]*\r?)$",
        lambda match: match[1] + saves.name.encode() + match[2],
        (game / "fsgame.ltx").read_bytes(),
    )
    if count != 1:
        raise ValueError("Expected one appdata mapping in the original fsgame.ltx.")
    if package:
        # Load the matching Modded Exes data only from Engine C's config.
        resources = game / f"db-{suffix}"
        symbols = binary.with_suffix(".pdb")
        package_db = package / "db/mods/00_modded_exes_gamedata.db0"
        package_pdb = package / "bin/AnomalyDX11.pdb"
        if not package_db.is_file() or not package_pdb.is_file():
            raise ValueError("Engine C's release archive or debug symbols are missing.")
        targets.extend((resources, symbols))
        filesystem, count = re.subn(
            rb"(?m)^(\$arch_dir_resource\$[^\r\n|]*\|[^\r\n|]*\|[ \t]*)\$arch_dir\$(\s*\|[ \t]*)mods(\\[ \t]*\r?)$",
            lambda match: match[1] + b"$fs_root$" + match[2] + resources.name.encode() + match[3],
            filesystem,
        )
        if count != 1:
            raise ValueError("Expected one archive resource mapping in the original fsgame.ltx.")
    original_ini = ini.read_bytes()
    test_ini = mo2_config(original_ini, entry, binary.name, fsgame.name)
    if test_ini == original_ini and (saves / "savedgames").is_dir() and all(path.exists() for path in targets):
        if fsgame.read_bytes() != filesystem:
            raise ValueError(f"The existing Engine {variant} filesystem config differs from the expected copy.")
        if variant not in ("B", "C") and not filecmp.cmp(engine, binary, shallow=False):
            if not update_existing:
                raise ValueError(f"Engine {variant} already uses a different executable. Pick another variant name.")
            if dry_run:
                print(f"Dry run. Would update {binary} from {engine}.")
            else:
                check_game_closed()
                with tempfile.TemporaryDirectory(prefix=".engine-patched-", dir=binary.parent) as temp:
                    staged = Path(temp) / binary.name
                    shutil.copy2(engine, staged)
                    check_game_closed()
                    staged.replace(binary)
                print(f"Updated {binary} from {engine}.")
        print(f"Engine {variant} is already set up. Keeping its saves in {saves}.", flush=True)
        return
    if test_ini == original_ini:
        raise ValueError(f"The Engine {variant} entry exists but its test files are incomplete.")
    for target in targets:
        if os.path.lexists(target):
            raise ValueError(f"{target} already exists. Existing test files were left in place.")
    backup = root / "backups" / (f"appdata-before-{suffix}-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    print(f"Save and MO2 backup: {backup}")
    print(f"Engine {variant} files: " + ", ".join(map(str, targets)))
    if dry_run:
        print(f"Dry run. Would add the MO2 entry {entry}.")
        return

    check_game_closed()
    backup.parent.mkdir(exist_ok=True)
    backup.mkdir()
    shutil.copytree(appdata, backup / "appdata")
    shutil.copy2(ini, backup / ini.name)
    with tempfile.TemporaryDirectory(prefix=f".{suffix}-", dir=backup) as temp:
        stage = Path(temp)
        ignore = shutil.ignore_patterns("shaders_cache", "logs") if package else None
        shutil.copytree(backup / "appdata", stage / saves.name, ignore=ignore)
        (stage / fsgame.name).write_bytes(filesystem)
        shutil.copy2(engine, stage / binary.name)
        if package:
            shutil.copytree(game / "db/mods", stage / resources.name)
            shutil.copy2(package_db, stage / resources.name / package_db.name)
            shutil.copy2(package_pdb, stage / symbols.name)
        (stage / ini.name).write_bytes(test_ini)
        shutil.copymode(ini, stage / ini.name)
        check_game_closed()
        if ini.read_bytes() != original_ini:
            raise ValueError("MO2 settings changed during the backup. Close MO2 and retry.")
        installed = []
        try:
            for target in targets:
                if os.path.lexists(target):
                    raise ValueError(f"Another process created {target}.")
                (stage / target.name).rename(target)
                installed.append(target)
            (stage / ini.name).replace(ini)
        except (OSError, ValueError):
            for target in reversed(installed):
                if target.is_dir():
                    shutil.rmtree(target)
                else:
                    target.unlink()
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    project = Path(__file__).resolve().parent
    parser.add_argument("--root", type=Path, default=Path.home() / "Games/stalker-gamma")
    parser.add_argument("--variant", default="B", help="B, C, patched, or a name for a custom build")
    parser.add_argument("--engine", type=Path, help="path to the executable for Engine B or a custom build")
    parser.add_argument("--dry-run", action="store_true", help="check paths and show what would change")
    parser.add_argument("--play", action="store_true", help="launch the selected engine after setup")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}", args.variant):
        parser.error("--variant must use 1 to 32 letters, digits, underscores or hyphens")
    if args.variant.upper() == "A":
        parser.error("Engine A is launched directly with stalker-gamma-linux play")
    args.variant = args.variant.upper() if args.variant.upper() in ("B", "C") else args.variant.lower()
    update_patched = args.variant == "patched" and args.engine is None
    if args.variant not in ("B", "C") and args.engine is None and not update_patched:
        parser.error("custom variants require --engine")
    target = args.root.expanduser().absolute()
    entry = f"Anomaly (DX11) - Engine {args.variant}"
    launch = ["stalker-gamma-linux", "play", "--target", str(target), "--executable", entry]
    try:
        if args.variant == "C" and args.engine:
            raise ValueError("Engine C uses the official November MT package.")
        package = project / ".build" / NOVEMBER_BUILD if args.variant == "C" else None
        engine = args.engine or (package / "bin/AnomalyDX11.exe" if package else project / ".build/dx11-msvc/AnomalyDX11.exe")
        if update_patched:
            engine = project / ".build/AnomalyDX11-patched.exe"
            if not engine.is_file():
                raise ValueError("Build the patched branch with cross-build/build-dx11.sh first.")
        if args.play and not args.dry_run and shutil.which(launch[0]) is None:
            raise ValueError("stalker-gamma-linux was not found on PATH.")
        root = target.resolve()
        lock = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            setup(root, engine.expanduser(), args.variant, entry, args.dry_run, package,
                  update_existing=update_patched)
            if args.play and not args.dry_run:
                check_game_closed()
                print(f"Launching Engine {args.variant}: {shlex.join(launch)}", flush=True)
                return subprocess.run(launch).returncode
        finally:
            os.close(lock)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(f"To play Engine {args.variant}: {shlex.join(launch)}")
    print(f"To play Engine A: {shlex.join(launch[:4])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
