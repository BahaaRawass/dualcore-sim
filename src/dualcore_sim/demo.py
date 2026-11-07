"""Live cycle-by-cycle demonstration and reproducible trace generation."""

import argparse
import json
from pathlib import Path
from typing import Callable

from .scenarios import SCENARIO_NAMES, make_scenario
from .trace import format_record, save_trace


def run_scenario(name: str, *, pause: bool = False, quiet: bool = False,
                 max_cycles: int = 1000, output: Path | None = None,
                 pause_fn: Callable[[str], str] = input) -> dict:
    if type(max_cycles) is not int or max_cycles < 1:
        raise ValueError("max_cycles must be a positive integer")
    scenario = make_scenario(name)
    initial = scenario.initial_state()
    records = []
    if not quiet:
        print(f"\n=== {name.upper()} ===")
        print("Registers and memory values are HEX; PC and clock numbers are decimal.")
    cycles = 0
    while not scenario.halted:
        if cycles >= max_cycles:
            raise RuntimeError(f"{name}: max-cycle limit {max_cycles} reached")
        if pause:
            pause_fn(f"{name}: Enter to execute clock {cycles + 1} (Ctrl+C to stop) ")
        rows = scenario.tick()
        cycles += 1
        records.extend(rows)
        if not quiet:
            for row in rows:
                print(format_record(row))
    scenario.validate(cycles)
    result = {"scenario": name, "cycles": cycles, "records": len(records),
              "status": "PASS", "summary": scenario.summary}
    if output:
        initial["result"] = result
        save_trace(output / name, records, initial)
    print(f"PASS {name}: {scenario.summary} ({cycles} clocks)")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=("all", *SCENARIO_NAMES), default="all")
    parser.add_argument("--step", action="store_true", help="pause before each clock, then show both cores")
    parser.add_argument("--quiet", action="store_true", help="print checked summaries only")
    parser.add_argument("--max-cycles", type=int, default=1000, help="per-scenario runaway limit")
    parser.add_argument("--save", type=Path, help="save full JSON and readable TXT traces to this directory")
    args = parser.parse_args()
    if args.quiet and args.step:
        parser.error("--quiet and --step cannot be combined")
    names = SCENARIO_NAMES if args.scenario == "all" else (args.scenario,)
    try:
        results = [run_scenario(name, pause=args.step, quiet=args.quiet,
                                max_cycles=args.max_cycles, output=args.save) for name in names]
        if args.save:
            (args.save / "summary.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
        print(f"\nPASS: {len(results)} scenario(s); {sum(r['cycles'] for r in results)} total clocks.")
    except (ValueError, RuntimeError, AssertionError, OSError) as error:
        parser.error(str(error))
    except (KeyboardInterrupt, EOFError):
        print("\nDemo stopped by presenter.")


if __name__ == "__main__":
    main()
