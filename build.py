from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent
SRC_DIR = ROOT / "fluency_random_drill"
DIST_DIR = ROOT / "dist"
OUTPUT_FILE = DIST_DIR / "fluency_random_drill.ankiaddon"

REQUIRED_FILES = [
    "__init__.py",
    "manifest.json",
    "config.json",
    "config.md",
]


def build() -> None:
    DIST_DIR.mkdir(exist_ok=True)

    missing = [name for name in REQUIRED_FILES if not (SRC_DIR / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing required files in {SRC_DIR}: {missing}")

    with zipfile.ZipFile(OUTPUT_FILE, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in REQUIRED_FILES:
            zf.write(SRC_DIR / name, arcname=name)

        license_file = ROOT / "LICENSE"
        if license_file.is_file():
            zf.write(license_file, arcname="LICENSE")

    print(f"Built successfully: {OUTPUT_FILE}")
    print("Archive contents:")
    with zipfile.ZipFile(OUTPUT_FILE, "r") as zf:
        for info in zf.infolist():
            print(f"  - {info.filename} ({info.file_size} bytes)")


if __name__ == "__main__":
    build()