"""Build the two small files that pip and npm install the number helper from. Needs Node.

    python make_packages.py

Installing from the GitHub address works too, but downloads every recording in this repository.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).parent
FILES = ["pyproject.toml", "package.json", "README.md", "LICENSE", "safe_numbers.py", "normaliser.py", "sarvam_api.py", "safe_numbers.mjs"]

with tempfile.TemporaryDirectory() as folder:  # only these files, so nothing private can slip in
    for name in FILES:
        shutil.copy(ROOT / name, folder)
    subprocess.run([sys.executable, "-m", "pip", "wheel", "-q", "--no-deps", "-w", ROOT / "docs", "."], cwd=folder, check=True)
    subprocess.run([shutil.which("npm"), "pack", "--silent", "--pack-destination", ROOT / "docs"], cwd=folder, check=True)
for path in sorted((ROOT / "docs").glob("sodhanai-*")):
    print(path.name, f"{path.stat().st_size / 1024:.0f} KB")
