# CLAUDE.md

## Project overview

This project validates initramfs list files by checking that all shared library
dependencies for included binaries are present. It parses the initramfs_list
format used by the Linux kernel's `usr/gen_init_cpio` tool.

## How to run

```bash
python initramfs-validation.py initramfs_list
```

## File format

The initramfs_list file uses these line types:
- `dir <dest> <mode> <uid> <gid>` - directories
- `nod <dest> <mode> <uid> <gid> <type> <major> <minor>` - device nodes
- `file <dest> <source> <mode> <uid> <gid>` - files
- Lines starting with `#` are comments

## Key decisions

- Only `file` lines are processed for dependency checking.
- The `ldd` command is used to resolve shared library dependencies (`ldd` already reports the full transitive chain).
- No recursive resolution needed — ideally most initramfs binaries are statically linked; if not, `ldd` catches everything in one pass.
- Statically linked binaries and scripts are detected and skipped gracefully.
