"""One command for a whole Anki import (owner 12/23: 流程再優化, card #1698).

Before this, every batch took five hand steps (close Anki, import_delivery, reopen Anki, rebuild the dashboard,
update the artifact) and a step was easy to forget. Now:

    python lexicon/tools/deck/import_batch.py <delivery folder> [<delivery folder> ...]
    python lexicon/tools/deck/import_batch.py --words <words folder> --tag 1501_1650 [--tag 1651_1800]

`--words/--tag` takes the translation session's layout (notes_<tag>.json + media_<tag>/ side by side) and first
arranges it as the fixed delivery folder deliv_<tag>/ (notes_<tag>.json + media/).

Steps: arrange folders → close Anki (asks it to close, waits until the process is gone; never kills it) →
import_delivery.py for each folder with the Anki venv (stops at the first failure) → reopen Anki → dashboard.py.
The dashboard artifact itself is updated by Manager afterwards (it needs the artifact tool).
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ANKI_PY = ROOT / ".ankienv" / "Scripts" / "python.exe"
ANKI_EXE = Path.home() / "AppData" / "Local" / "Programs" / "Anki" / "anki.exe"


def anki_running() -> bool:
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq anki.exe"], capture_output=True, text=True).stdout
    return "anki.exe" in out.lower()


def close_anki(tries: int = 10, wait: int = 12) -> bool:
    ps = "$p=Get-Process Anki -ErrorAction SilentlyContinue; if ($p) { $p.CloseMainWindow() | Out-Null }"
    for _ in range(tries):
        if not anki_running():
            return True
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)
        time.sleep(wait)
    return not anki_running()


def arrange(words: Path, tag: str) -> Path:
    d = words / f"deliv_{tag}"
    d.mkdir(exist_ok=True)
    notes = words / f"notes_{tag}.json"
    if notes.exists():
        shutil.copy2(notes, d / notes.name)
    for extra in ("guid_fields", "guid_animation", "clear"):
        p = words / f"{extra}_{tag}.json"
        if p.exists():
            shutil.copy2(p, d / f"{extra}.json")
    src, dst = words / f"media_{tag}", d / "media"
    if src.is_dir() and not dst.is_dir():
        shutil.move(str(src), str(dst))
    if not any(d.iterdir()):
        raise SystemExit(f"nothing to deliver for tag {tag} in {words}")
    return d


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folders", nargs="*")
    ap.add_argument("--words", help="folder holding notes_<tag>.json + media_<tag>/")
    ap.add_argument("--tag", action="append", default=[])
    ap.add_argument("--dry-run", action="store_true", help="arrange and dry-run the imports; Anki is left alone")
    ap.add_argument("--keep-closed", action="store_true", help="do not reopen Anki afterwards")
    a = ap.parse_args(argv)
    folders = [Path(f) for f in a.folders]
    if a.tag:
        if not a.words:
            ap.error("--tag needs --words")
        folders += [arrange(Path(a.words), t) for t in a.tag]
    if not folders:
        ap.error("no delivery folder given")
    for f in folders:
        if not f.is_dir():
            print(f"not a folder: {f}", file=sys.stderr)
            return 2
    was_open = anki_running()
    if not a.dry_run and not close_anki():
        print("Anki did not close (a dialog may be open); nothing imported", file=sys.stderr)
        return 3
    rc = 0
    for f in folders:
        cmd = [str(ANKI_PY), str(HERE / "import_delivery.py"), str(f)] + (["--dry-run"] if a.dry_run else [])
        print(f"== {f.name}", flush=True)
        rc = subprocess.run(cmd).returncode
        if rc:
            print(f"import failed for {f} (exit {rc}); later folders skipped", file=sys.stderr)
            break
    if not a.dry_run:
        if (was_open or not a.keep_closed) and not a.keep_closed and ANKI_EXE.exists():
            subprocess.Popen([str(ANKI_EXE)], close_fds=True)
        subprocess.run([sys.executable, str(HERE / "dashboard.py")])
    return rc


if __name__ == "__main__":
    sys.exit(main())
