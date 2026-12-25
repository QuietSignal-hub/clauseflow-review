"""Download the CUAD v1 dataset (The Atticus Project, CC BY 4.0) into eval/data/.

Usage: python -m eval.download_cuad
Source: the dataset's GitHub repository (data.zip). The archive is tens of megabytes.
eval/data/ is git-ignored: the dataset is not redistributed with this repository.
"""

import zipfile
from pathlib import Path

import httpx

from . import REPO_ROOT

URL = "https://github.com/TheAtticusProject/cuad/raw/main/data.zip"
DATA_DIR = REPO_ROOT / "eval" / "data"


def main() -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    archive = DATA_DIR / "data.zip"
    if not archive.exists():
        print(f"Downloading {URL} ...")
        with httpx.stream("GET", URL, follow_redirects=True, timeout=120) as response:
            response.raise_for_status()
            with archive.open("wb") as f:
                for chunk in response.iter_bytes():
                    f.write(chunk)
    with zipfile.ZipFile(archive) as zf:
        for member in zf.namelist():
            target = (DATA_DIR / member).resolve()
            if DATA_DIR.resolve() not in target.parents and target != DATA_DIR.resolve():
                raise SystemExit(f"Refusing to extract unsafe path: {member}")
        zf.extractall(DATA_DIR)
    json_files = sorted(DATA_DIR.rglob("*.json"))
    print("Extracted JSON files:")
    for path in json_files:
        print("  ", path.relative_to(REPO_ROOT))
    print("Use the full-dataset file (CUADv1.json) with: python -m eval.run_extraction --cuad <path>")
    return DATA_DIR


if __name__ == "__main__":
    main()
