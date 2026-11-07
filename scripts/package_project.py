"""Create a portable submission archive without environments, caches or Git internals."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def main():
    target = ROOT / "output" / "dualcore_project.zip"
    files = [ROOT / name for name in ("README.md", "demo.py", "pyproject.toml", "uv.lock",
                                      ".python-version", ".gitignore", ".gitattributes", "CCEE 324-Project Instructions.pdf")]
    for folder in ("src", "tests", "milestones", "examples", "docs", "results", "scripts", "output/pdf"):
        files.extend(p for p in (ROOT / folder).rglob("*")
                     if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc")
    with ZipFile(target, "w", ZIP_DEFLATED) as archive:
        for path in sorted(files):
            archive.write(path, arcname="dualcore_project/" + path.relative_to(ROOT).as_posix())
    with ZipFile(target) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("archive CRC validation failed")
        print(f"Packaged {len(archive.namelist())} files; CRC check passed.")
    print(f"output/dualcore_project.zip ({target.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
