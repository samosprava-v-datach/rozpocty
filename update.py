"""Collect the data of all cities, or of the named ones: python update.py [--stored] [trnava ...]

Every city runs on its own. When one fails, it keeps its last valid data and the others go on.
"""

from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def main() -> None:
    options = [a for a in sys.argv[1:] if a.startswith("-")]
    chosen = [a for a in sys.argv[1:] if not a.startswith("-")]
    scripts = {p.parent.name: p for p in sorted((ROOT / "cities").glob("*/collect.py"))}
    if unknown := set(chosen) - scripts.keys():
        raise SystemExit(f"unknown cities: {', '.join(sorted(unknown))}")
    jobs = {"comparison": ROOT / "compare.py"} | {name: scripts[name] for name in chosen or scripts}
    failed = [name for name, path in jobs.items() if subprocess.run([sys.executable, str(path), *options]).returncode]
    if failed:
        raise SystemExit(f"Kept the old data of: {', '.join(failed)}")


if __name__ == "__main__":
    main()
