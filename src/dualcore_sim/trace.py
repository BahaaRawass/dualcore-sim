"""Readable terminal traces and lossless JSON traces from the same records."""

import json
from pathlib import Path


def format_record(record: dict) -> str:
    r = record
    registers = " ".join(f"R{i}={value:02X}" for i, value in enumerate(r["registers_after"]))
    detail = ""
    if r["memory_read"]:
        address, value = r["memory_read"]
        detail += f" LOAD M[{address:02X}]={value:02X}"
    if r["memory_write"]:
        w = r["memory_write"]
        detail += f" STORE M[{w['address']:02X}]={w['value']:02X} {'OK' if w['committed'] else 'DROPPED'}"
    if r["branch_taken"]:
        detail += " BRANCH TAKEN"
    if r["halted"]:
        detail += " HALTED"
    return (f"C{r['cycle']:03d} Core{r['core']} PC {r['pc_before']:03d}->{r['pc_after']:03d} "
            f"[{r['word'] or '----'}] {r['instruction']:<20} | {registers}{detail}")


def save_trace(path: Path, records: list[dict], metadata: dict | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.with_suffix(".json").write_text(json.dumps({"metadata": metadata or {}, "cycles": records}, indent=2) + "\n", encoding="utf-8")
    path.with_suffix(".txt").write_text("\n".join(format_record(row) for row in records) + "\n", encoding="utf-8")
