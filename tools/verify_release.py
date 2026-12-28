"""Recheck a clean KAAN source checkout. Does not access a physical board."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def run(*args, directory=ROOT):
    print("+", *args, flush=True)
    subprocess.run([sys.executable, *args], cwd=directory, check=True)


def check_links():
    errors = []
    for folder in ("docs", "hardware", "bench", "submission", "."):
        directory = ROOT / folder
        paths = directory.glob("*.md") if folder == "." else directory.rglob("*.md")
        for doc in paths:
            for link in re.findall(r"\]\(([^) ]+)\)", doc.read_text(encoding="utf8")):
                name = link.split("#", 1)[0]
                if name and ":" not in name and not (doc.parent / name).exists():
                    errors.append(f"{doc.relative_to(ROOT)} -> {name}")
    if errors:
        raise SystemExit("\n".join(errors))
    print("Local Markdown file targets exist.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", action="store_true", help="also regenerate reference comparisons in memory")
    args = parser.parse_args()
    check_links()
    if not all(shutil.which(tool) for tool in ("gcc", "g++")):
        print("Host compilers unavailable. Check the skipped count before reporting full coverage.")
    run("-m", "unittest", "discover", "-s", "tests")
    run("bench/test_station.py")
    run("bench/test_diagnostics.py")
    run("test_bench.py", directory=ROOT / "bench" / "legacy")
    run("tools/check_results.py")
    run("tools/factory_report.py")
    run("tools/pack_gallery.py")
    if args.reference:
        run("-m", "sims.check_reference", "--check")
        run("-m", "sims.check_reference_shared", "--check")
    print("Requested checks finished. Physical acceptance is separate.")


if __name__ == "__main__":
    main()
