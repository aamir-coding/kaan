"""Create a submission ZIP from the reviewed, simulated gallery only."""
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1] / "submission"


def main():
    directory = ROOT / "screenshots"
    shots = sorted(directory.glob("*.png"))
    if [p.name[:3] for p in shots] != [f"{i:02d}_" for i in range(1,18)]:
        raise SystemExit("Expected 17 numbered screenshots.")
    for path in shots:
        with path.open("rb") as fh:
            if fh.read(8) != b"\x89PNG\r\n\x1a\n" or path.stat().st_size < 5000:
                raise SystemExit(f"Check {path.name}")
    target = ROOT / "KAAN_simulated_gallery.zip"
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for path in [directory / "README.txt", *shots]:
            z.write(path, path.name)
    with zipfile.ZipFile(target) as z:
        if z.testzip() is not None:
            raise SystemExit("Gallery archive integrity check failed.")
    print(f"Packed {len(shots)} simulated screenshots into {target.name}")


if __name__ == "__main__":
    main()
