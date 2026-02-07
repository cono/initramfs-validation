#!/usr/bin/env python3
"""Validate that an initramfs list file includes all shared library dependencies."""

import subprocess
import sys
from pathlib import Path


def parse_initramfs_list(filepath):
    """Parse initramfs_list and return file entries as {dest: source} mapping."""
    files = {}
    with open(filepath) as f:
        for line in f:
            line = line.strip()
            if line.startswith("file"):
                parts = line.split()
                # file <dest> <source> <mode> <uid> <gid>
                if len(parts) >= 3:
                    dest = parts[1]
                    source = parts[2]
                    files[dest] = source
    return files


def run_ldd(filepath):
    """Run ldd on a file and return list of resolved library paths.

    Returns None if the file is statically linked or not a dynamic executable.
    """
    try:
        result = subprocess.run(
            ["ldd", filepath],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None

    if result.returncode != 0:
        return None

    if "not a dynamic executable" in result.stdout or "statically linked" in result.stdout:
        return None

    libs = []
    for line in result.stdout.splitlines():
        line = line.strip()
        # Formats:
        #   libfoo.so.1 => /lib64/libfoo.so.1 (0x...)
        #   /lib64/ld-linux-x86-64.so.2 (0x...)
        #   linux-vdso.so.1 (0x...)  -- virtual, skip
        if "=>" in line:
            parts = line.split("=>")
            if len(parts) == 2:
                right = parts[1].strip()
                if right.startswith("/"):
                    lib_path = right.split()[0]
                    libs.append(lib_path)
                elif "not found" in right:
                    lib_name = parts[0].strip()
                    print(f"  warning: {filepath}: {lib_name} not found on system")
        elif line.startswith("/"):
            lib_path = line.split()[0]
            libs.append(lib_path)

    return libs


def validate(initramfs_list_path):
    """Validate initramfs list and return (missing_libs, file_entries, ldd_results)."""
    file_entries = parse_initramfs_list(initramfs_list_path)

    # Build sets for lookup
    sources_in_initramfs = set(file_entries.values())
    dests_in_initramfs = set(file_entries.keys())

    # Resolve real paths to handle symlinks
    resolved_sources = set()
    for s in sources_in_initramfs:
        try:
            resolved_sources.add(str(Path(s).resolve()))
        except OSError:
            pass

    ldd_results = {}  # source -> libs (or None)
    missing = {}  # lib_path -> set of dest files that need it

    for dest, source in file_entries.items():
        if source not in ldd_results:
            ldd_results[source] = run_ldd(source)

        libs = ldd_results[source]
        if libs is None:
            continue

        for lib in libs:
            lib_resolved = str(Path(lib).resolve()) if Path(lib).exists() else lib

            in_sources = lib in sources_in_initramfs or lib_resolved in resolved_sources
            in_dests = lib in dests_in_initramfs

            if not in_sources and not in_dests:
                if lib not in missing:
                    missing[lib] = set()
                missing[lib].add(dest)

    return missing, file_entries, ldd_results


def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <initramfs_list>", file=sys.stderr)
        sys.exit(2)

    initramfs_list_path = sys.argv[1]

    if not Path(initramfs_list_path).is_file():
        print(f"Error: {initramfs_list_path} not found", file=sys.stderr)
        sys.exit(2)

    print(f"Validating {initramfs_list_path}...")

    missing, file_entries, ldd_results = validate(initramfs_list_path)

    # Print summary
    total_files = len(file_entries)
    static = sum(1 for s in file_entries.values() if ldd_results.get(s) is None)
    dynamic = total_files - static

    print(f"\nFiles in initramfs list: {total_files}")
    print(f"  Dynamic: {dynamic}")
    print(f"  Static/script/other: {static}")

    if missing:
        print(f"\nMISSING {len(missing)} libraries:")
        for lib, needed_by in sorted(missing.items()):
            print(f"  {lib}")
            for f in sorted(needed_by):
                print(f"    required by: {f}")
        sys.exit(1)
    else:
        print("\nAll shared library dependencies are satisfied.")
        sys.exit(0)


if __name__ == "__main__":
    main()
