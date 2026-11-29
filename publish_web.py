"""
Build the online version of SkillSwap as plain files, for InfinityFree
(or any host that only serves static files).

    ../.venv/bin/python publish_web.py

Then upload everything INSIDE dist/ (including .htaccess) to your site's htdocs folder.

How it works: `flet publish` turns the app into a static website where Python runs
inside each visitor's browser (Pyodide). That means:
- the data must live online, so MOCKAPI_URL in config.py has to be set;
- the app is built from a clean copy with only the code. The local data file, tests
  and docs never end up on the website (everything in the build is public).
"""

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import config

HERE = Path(__file__).resolve().parent
DIST = HERE / "dist"

# Only these go online.
APP_FILES = ["main.py", "app.py", "config.py", "models.py", "storage.py", "auth.py",
             "matching.py", "swaps.py", "stats.py", "seed_data.py", "requirements.txt"]
APP_DIRS = ["ui", "views", "assets"]   # assets: SkillSwap name and icons for "Install app"

# InfinityFree silently deletes files bigger than this (bytes).
SIZE_LIMITS = {".js": 1_000_000, ".mjs": 1_000_000, ".html": 1_000_000, ".htaccess": 10_000}
DEFAULT_LIMIT = 10_000_000

# Too big for InfinityFree, and only used by old browsers without WebAssembly GC.
DROP = ["main.dart.js", "main.dart.js.map"]

HTACCESS = """\
# SkillSwap: serve WebAssembly with the right type (browsers refuse to run it otherwise)
AddType application/wasm .wasm
AddType text/javascript .mjs
"""


def stage_app(target: Path, api_url: str) -> None:
    """Copy just the app code into `target`, with the mockapi URL filled in."""
    for name in APP_FILES:
        shutil.copy2(HERE / name, target / name)
    for name in APP_DIRS:
        shutil.copytree(HERE / name, target / name, ignore=shutil.ignore_patterns("__pycache__"))
    cfg = target / "config.py"
    text, count = re.subn(r'(?m)^MOCKAPI_URL = .*$', f"MOCKAPI_URL = {api_url!r}", cfg.read_text())
    if count != 1:
        sys.exit("Couldn't find the MOCKAPI_URL line in config.py")
    cfg.write_text(text)


def check_sizes(folder: Path) -> list[str]:
    problems = []
    for path in folder.rglob("*"):
        if path.is_file():
            limit = SIZE_LIMITS.get(path.suffix or path.name, DEFAULT_LIMIT)
            if path.stat().st_size > limit:
                problems.append(f"{path.relative_to(folder)} is {path.stat().st_size / 1e6:.1f} MB "
                                f"(limit {limit / 1e6:g} MB)")
    return problems


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--api-url", default=config.MOCKAPI_URL,
                        help="mockapi.io base URL (default: MOCKAPI_URL from config.py)")
    args = parser.parse_args()
    api_url = args.api_url.strip().rstrip("/")
    if not api_url:
        sys.exit("Set MOCKAPI_URL in config.py first (or pass --api-url). See README: 'Put it online'.")

    with tempfile.TemporaryDirectory(prefix="skillswap-web-") as tmp:
        stage = Path(tmp)
        stage_app(stage, api_url)
        subprocess.run(
            [sys.executable, "-m", "flet_cli.cli", "publish", "main.py",
             "--distpath", str(DIST),
             "--web-renderer", "skwasm",          # uses main.dart.wasm (fits InfinityFree's limits)
             "--route-url-strategy", "hash",      # /#/discover: works on any host, no server rules
             "--app-name", "SkillSwap", "--app-short-name", "SkillSwap",
             "--app-description", "Teach what you know. Learn what you don't."],
            cwd=stage, check=True,
        )

    for name in DROP:
        (DIST / name).unlink(missing_ok=True)
    (DIST / ".htaccess").write_text(HTACCESS)

    problems = check_sizes(DIST)
    files = [p for p in DIST.rglob("*") if p.is_file()]
    total = sum(p.stat().st_size for p in files) / 1e6
    print(f"\nBuilt {len(files)} files ({total:.1f} MB) in {DIST}")
    print(f"Data: {api_url}")
    if problems:
        print("\nThese files are over InfinityFree's size limits and would be deleted:")
        print("\n".join(f"  - {p}" for p in problems))
        sys.exit(1)
    print("All files are within InfinityFree's size limits.")
    print("Next: upload everything inside dist/ (including .htaccess) to htdocs.")


if __name__ == "__main__":
    main()
