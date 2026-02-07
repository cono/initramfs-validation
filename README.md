# initramfs-validation

Validates that an initramfs list file includes all shared library dependencies
required by its binaries.

## Usage

```bash
python initramfs-validation.py <initramfs_list_file>
```

## What it does

1. Parses the initramfs list file and extracts all `file` entries.
2. For each file entry, runs `ldd` on the source binary to discover shared
   library dependencies.
3. Recursively resolves dependencies (libraries may depend on other libraries).
4. Reports any libraries that are required but missing from the initramfs list.

## Example

```bash
$ python initramfs-validation.py initramfs_list
```

If all dependencies are satisfied, the script exits with code 0. If there are
missing libraries, it prints them and exits with code 1.
