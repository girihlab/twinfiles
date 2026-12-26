"""Find duplicate files by content. Reports only: it never deletes anything."""
import argparse
import hashlib
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

HEAD = 64 * 1024


def _hash(path, limit=None):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        if limit:
            h.update(f.read(limit))
        else:
            while chunk := f.read(1 << 20):
                h.update(chunk)
    return h.digest()


def _regroup(groups, key, on_error):
    for group in groups:
        buckets = defaultdict(list)
        for path in group:
            try:
                buckets[key(path)].append(path)
            except OSError as e:
                on_error(e)
        yield from (b for b in buckets.values() if len(b) > 1)


def find_duplicates(roots, min_size=1, on_error=lambda e: None):
    """Return [(size, [paths])], largest waste first. Links to one file count once."""
    by_size, seen = defaultdict(list), set()
    for root in roots:
        for folder, dirs, names in os.walk(root, onerror=on_error):
            dirs.sort()
            for name in sorted(names):
                path = Path(folder, name)
                try:
                    if path.is_symlink() or not path.is_file():
                        continue
                    st = path.stat()
                except OSError as e:
                    on_error(e)
                    continue
                if st.st_size < min_size or (st.st_dev, st.st_ino) in seen:
                    continue
                seen.add((st.st_dev, st.st_ino))
                by_size[st.st_size].append(path)
    result = []
    for size, paths in by_size.items():
        if len(paths) < 2:
            continue
        groups = _regroup([paths], lambda p: _hash(p, HEAD), on_error)
        if size > HEAD:
            groups = _regroup(groups, _hash, on_error)
        result += [(size, g) for g in groups]
    return sorted(result, key=lambda r: -r[0] * (len(r[1]) - 1))


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def main(argv=None):
    p = argparse.ArgumentParser(prog="twinfiles", description="Find duplicate files by content. Never deletes.")
    p.add_argument("folders", nargs="+", type=Path)
    p.add_argument("--min-size", type=int, default=1, metavar="BYTES")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    a = p.parse_args(argv)
    for f in a.folders:
        if not f.is_dir():
            p.error(f"{f} is not a folder")
    groups = find_duplicates(a.folders, max(0, a.min_size), lambda e: print(f"skipped: {e}", file=sys.stderr))
    if a.json:
        print(json.dumps([{"size": s, "files": list(map(str, g))} for s, g in groups], ensure_ascii=False, indent=2))
        return 0
    for size, paths in groups:
        print(f"{len(paths)} copies, {human(size)} each")
        print("".join(f"  {path}\n" for path in paths))
    waste = sum(s * (len(g) - 1) for s, g in groups)
    print(f"{len(groups)} group(s) of duplicates, {human(waste)} could be freed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
