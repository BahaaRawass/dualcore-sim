"""Capture the actual full-suite and full-demo outputs; stop on any failure."""
import json
from pathlib import Path
import platform
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def capture(command: list[str], filename: str) -> str:
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    text = completed.stdout + completed.stderr
    (RESULTS / filename).write_text(text, encoding="utf-8")
    if completed.returncode:
        print(text)
        raise SystemExit(completed.returncode)
    return text


def main():
    RESULTS.mkdir(exist_ok=True)
    test_command = ["uv", "run", "pytest", "-q", "--junitxml=results/pytest.xml"]
    demo_command = ["uv", "run", "python", "demo.py", "--save", "results/traces"]
    tests = capture(test_command, "pytest.txt")
    demo = capture(demo_command, "demo_output.txt")
    suites = ET.parse(RESULTS / "pytest.xml").getroot().findall("testsuite")
    counts = {key: sum(int(s.attrib.get(key, 0)) for s in suites)
              for key in ("tests", "failures", "errors", "skipped")}
    verification = {"python": platform.python_version(), "platform": platform.platform(),
                    "test_command": " ".join(test_command), "demo_command": " ".join(demo_command),
                    "pytest": counts, "alu_operand_checks": 8 * 256 * 256,
                    "demo": json.loads((RESULTS / "traces" / "summary.json").read_text())}
    (RESULTS / "verification.json").write_text(json.dumps(verification, indent=2) + "\n", encoding="utf-8")
    print(tests.strip())
    print("\n".join(line for line in demo.splitlines() if line.startswith("PASS")))
    print("Saved results/pytest.txt, pytest.xml, demo_output.txt, verification.json and traces/.")


if __name__ == "__main__":
    main()
