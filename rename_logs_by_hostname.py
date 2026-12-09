#!/usr/bin/env python3
"""Rename network device log files using hostnames found in config text."""

from __future__ import annotations

import argparse
import re
from pathlib import Path


CONFIG_EXTENSIONS = {
    ".cfg",
    ".conf",
    ".config",
    ".log",
    ".txt",
}

HOSTNAME_PATTERNS = [
    re.compile(r"^\s*hostname\s+(?P<hostname>\S+)\s*$", re.IGNORECASE),
    re.compile(r"^\s*hostname\s*:\s*(?P<hostname>\S+)\s*$", re.IGNORECASE),
    re.compile(r"^\s*set\s+system\s+host-name\s+(?P<hostname>\S+)\s*$", re.IGNORECASE),
    re.compile(r"^\s*system\s+name\s+(?P<hostname>\S+)\s*$", re.IGNORECASE),
    re.compile(r"^\s*sysname\s+(?P<hostname>\S+)\s*$", re.IGNORECASE),
    re.compile(r"^\s*switchname\s+(?P<hostname>\S+)\s*$", re.IGNORECASE),
    re.compile(
        r"^\s*(?P<hostname>[A-Za-z0-9][A-Za-z0-9_.-]*)\s+uptime\s+is\b",
        re.IGNORECASE,
    ),
]

INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def read_text(path: Path) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp949", "euc-kr", "latin-1"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("unknown", b"", 0, 1, f"Could not decode {path}")


def clean_hostname(hostname: str) -> str:
    hostname = hostname.strip().strip("'\"")
    hostname = INVALID_FILENAME_CHARS.sub("_", hostname)
    hostname = hostname.rstrip(". ")
    if not hostname:
        raise ValueError("Hostname is empty after filename cleanup")
    return hostname


def find_hostname(config_text: str) -> str | None:
    for line in config_text.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "!", ";")):
            continue

        for pattern in HOSTNAME_PATTERNS:
            match = pattern.match(line)
            if match:
                return clean_hostname(match.group("hostname"))

    return None


def unique_destination(path: Path) -> Path:
    if not path.exists():
        return path

    counter = 1
    while True:
        candidate = path.with_name(f"{path.stem}_{counter}{path.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def base_name(path: Path) -> str:
    """File name without a known extension.

    Names such as "10.1.1.1" or "sw01" have no known extension, so the whole
    name is the base (".1" is not treated as an extension).
    """
    if path.suffix.lower() in CONFIG_EXTENSIONS:
        return path.stem
    return path.name


def iter_files(path: Path, recursive: bool) -> list[Path]:
    if path.is_file():
        return [path]

    pattern = "**/*" if recursive else "*"
    return sorted(item for item in path.glob(pattern) if item.is_file())


def build_config_map(config_dir: Path, recursive: bool) -> dict[str, Path]:
    configs = {}
    for path in iter_files(config_dir, recursive):
        configs[base_name(path).lower()] = path
    return configs


def rename_log(log_path: Path, hostname: str, dry_run: bool) -> Path:
    target = log_path.with_name(f"{hostname}.log")
    if target == log_path:
        return log_path

    destination = unique_destination(target)

    if not dry_run:
        log_path.rename(destination)

    return destination


def hostname_from_log_or_config(
    log_path: Path,
    config_map: dict[str, Path] | None,
) -> tuple[str | None, Path]:
    config_path = log_path
    if config_map is not None:
        config_path = config_map.get(base_name(log_path).lower(), log_path)

    return find_hostname(read_text(config_path)), config_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Rename log files to the hostname found in device config text."
    )
    parser.add_argument(
        "log_dir",
        nargs="?",
        type=Path,
        help="Log file or directory containing log files. If omitted, a folder picker opens.",
    )
    parser.add_argument(
        "--config-dir",
        type=Path,
        help="Optional directory containing config files with the same basename as each log file.",
    )
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="Search log/config directories recursively. This is enabled by default.",
    )
    parser.add_argument(
        "--no-recursive",
        action="store_false",
        dest="recursive",
        help="Process only files directly inside the selected directory.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned renames without changing files.",
    )
    parser.set_defaults(recursive=True)
    return parser.parse_args()


def select_folder() -> Path | None:
    try:
        import tkinter as tk
        from tkinter import filedialog
    except ImportError:
        print("ERROR: tkinter is not available. Pass a folder path on the command line.")
        return None

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    selected = filedialog.askdirectory(title="Select log folder")
    root.destroy()

    return Path(selected) if selected else None


def main() -> int:
    args = parse_args()
    if args.log_dir is None:
        selected_path = select_folder()
        if selected_path is None:
            print("Canceled: no folder selected.")
            return 1
        args.log_dir = selected_path

    log_path = args.log_dir.resolve()
    if not log_path.exists():
        print(f"ERROR: log path does not exist: {log_path}")
        return 2

    config_map = None
    if args.config_dir:
        config_dir = args.config_dir.resolve()
        if not config_dir.is_dir():
            print(f"ERROR: config_dir does not exist or is not a directory: {config_dir}")
            return 2
        config_map = build_config_map(config_dir, args.recursive)

    changed = 0
    skipped = 0
    for current_log_path in iter_files(log_path, args.recursive):
        hostname, source_path = hostname_from_log_or_config(current_log_path, config_map)
        if hostname is None:
            print(f"SKIP: hostname not found: {current_log_path}")
            skipped += 1
            continue

        destination = rename_log(current_log_path, hostname, args.dry_run)
        if destination == current_log_path:
            print(f"OK: already named: {current_log_path}")
            skipped += 1
            continue

        action = "DRY-RUN" if args.dry_run else "RENAMED"
        print(f"{action}: {current_log_path} -> {destination} (hostname from {source_path})")
        changed += 1

    print(f"Done. changed={changed}, skipped={skipped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
