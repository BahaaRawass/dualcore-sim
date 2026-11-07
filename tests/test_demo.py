"""Integration checks for every saved example and the live presentation path."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

from dualcore_sim.assembler import assemble, disassemble
from dualcore_sim.demo import run_scenario
from dualcore_sim.scenarios import EXAMPLES, SCENARIO_NAMES


@pytest.mark.parametrize("name", SCENARIO_NAMES)
def test_each_demo_scenario_and_saved_trace(name, tmp_path):
    result = run_scenario(name, quiet=True, output=tmp_path)
    assert result["status"] == "PASS"
    trace = json.loads((tmp_path / f"{name}.json").read_text())
    assert trace["metadata"]["result"] == result
    rows = trace["cycles"]
    assert len(rows) == result["records"]
    assert max(row["cycle"] for row in rows) == result["cycles"]
    for row in rows:
        assert len(row["registers_after"]) == 8
        if row["word"]:
            assert row["decoded"]["word"] == int(row["word"], 16)
            assert disassemble(int(row["word"], 16)) == row["instruction"]
    assert (tmp_path / f"{name}.txt").read_text().startswith("C001 Core0")


@pytest.mark.parametrize("source", sorted(EXAMPLES.glob("*.asm")), ids=lambda p: p.stem)
def test_examples_match_hex_and_roundtrip(source):
    words = assemble(source.read_text())
    assert words == [int(line, 16) for line in source.with_suffix(".hex").read_text().splitlines()]
    assert assemble("\n".join(disassemble(word) for word in words)) == words


def test_pause_is_per_clock_not_per_core():
    prompts = []
    result = run_scenario("independent", pause=True, quiet=True, pause_fn=lambda prompt: prompts.append(prompt))
    assert len(prompts) == result["cycles"] == 5


def test_demo_runaway_and_bad_inputs():
    with pytest.raises(RuntimeError, match="max-cycle limit"):
        run_scenario("bonus_loop", quiet=True, max_cycles=2)
    with pytest.raises(ValueError):
        run_scenario("missing", quiet=True)
    with pytest.raises(ValueError):
        run_scenario("single", quiet=True, max_cycles=0)


def test_demo_cli_and_assembler_cli(tmp_path):
    # Reuse the uv-selected interpreter, with no second environment manager.
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run([sys.executable, str(root / "demo.py"), "--quiet"],
                            capture_output=True, text=True, check=True)
    assert "PASS: 14 scenario(s); 83 total clocks." in result.stdout
    stepped = subprocess.run([sys.executable, str(root / "demo.py"), "--scenario", "single", "--step"],
                             input="\n" * 5, capture_output=True, text=True, check=True)
    assert "PASS single" in stepped.stdout and "clock 5" in stepped.stdout
    bad = subprocess.run([sys.executable, str(root / "demo.py"), "--max-cycles", "0"],
                         capture_output=True, text=True)
    assert bad.returncode != 0 and "positive integer" in bad.stderr


def test_assembler_disassembler_entry_points(monkeypatch, capsys, tmp_path):
    from dualcore_sim.assembler import main, disassemble_main
    output = tmp_path / "single.hex"
    monkeypatch.setattr(sys, "argv", ["assemble", str(EXAMPLES / "single_core.asm"), "-o", str(output)])
    main()
    assert output.read_text() == (EXAMPLES / "single_core.hex").read_text()
    monkeypatch.setattr(sys, "argv", ["disassemble", str(output)])
    disassemble_main()
    text = capsys.readouterr().out
    assert assemble(text) == assemble((EXAMPLES / "single_core.asm").read_text())
    monkeypatch.setattr(sys, "argv", ["assemble", str(tmp_path / "missing.asm")])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2
