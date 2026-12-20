"""``elec-tables``: command line for entering and checking normative tables.

elec-tables list [--standard iec]
elec-tables template <table_id> [-o entry.json]
elec-tables validate <file.json>...
elec-tables compare <entry_a.json> <entry_b.json> [--merge verified.json]
elec-tables status [--data-dir DIR]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

from elec_engine.core.errors import ElecEngineError
from elec_engine.data.entry_tools import compare, merge, template
from elec_engine.data.tables import parse_entry, parse_table, read_json
from elec_engine.standards import available_standards, coverage, find_table_spec, get_standard


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="elec-tables", description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)

    listing = commands.add_parser("list", help="tables each module needs")
    listing.add_argument("--standard")

    tpl = commands.add_parser("template", help="empty entry to fill from the standard")
    tpl.add_argument("table_id")
    tpl.add_argument("-o", "--output", type=Path)

    val = commands.add_parser("validate", help="check entries or verified tables")
    val.add_argument("files", nargs="+", type=Path)

    cmp_ = commands.add_parser("compare", help="compare two independent entries")
    cmp_.add_argument("first", type=Path)
    cmp_.add_argument("second", type=Path)
    cmp_.add_argument("--merge", type=Path, help="write the verified table if they match")
    cmp_.add_argument("--checked-on", type=date.fromisoformat, default=None)

    status = commands.add_parser("status", help="coverage of each module")
    status.add_argument("--data-dir", type=Path)

    args = parser.parse_args(argv)
    try:
        handler = {
            "list": _list,
            "template": _template,
            "validate": _validate,
            "compare": _compare,
            "status": _status,
        }[args.command]
        return handler(args)
    except ElecEngineError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


def _list(args: argparse.Namespace) -> int:
    modules = [get_standard(args.standard)] if args.standard else available_standards()
    for module in modules:
        print(f"{module.name} ({module.id}): {len(module.required_tables)} table(s)")
        for spec in module.required_tables:
            flag = "" if spec.locator_confirmed else "  [locator to confirm]"
            print(f"  {spec.table_id}\n    {spec.document}, {spec.locator}{flag}\n    {spec.title}")
    return 0


def _template(args: argparse.Namespace) -> int:
    text = json.dumps(template(find_table_spec(args.table_id)), ensure_ascii=False, indent=2)
    if args.output:
        if args.output.exists():
            print(f"error: {args.output} already exists", file=sys.stderr)
            return 2
        args.output.write_text(text + "\n", encoding="utf-8")
        print(f"written {args.output}")
    else:
        print(text)
    return 0


def _validate(args: argparse.Namespace) -> int:
    failures = 0
    for path in args.files:
        try:
            raw = read_json(path)
            kind, content = _parse_any(raw, path)
            find_table_spec(content.table_id).require(content)
        except ElecEngineError as error:
            failures += 1
            print(f"FAIL {path}: {error}")
        else:
            print(f"OK   {path} ({kind})")
    return 1 if failures else 0


def _compare(args: argparse.Namespace) -> int:
    first = parse_entry(read_json(args.first), args.first)
    second = parse_entry(read_json(args.second), args.second)
    for entry in (first, second):
        find_table_spec(entry.content.table_id).require(entry.content)
    differences = compare(first, second)
    if differences:
        print(f"{len(differences)} difference(s). Check each one against the standard:")
        for difference in differences:
            print(f"  - {difference}")
        return 1
    print("The two entries match.")
    if args.merge:
        verified = merge(first, second, args.checked_on or date.today())
        args.merge.write_text(json.dumps(verified, ensure_ascii=False, indent=2) + "\n", "utf-8")
        print(f"verified table written to {args.merge}")
    return 0


def _status(args: argparse.Namespace) -> int:
    for module in available_standards():
        result = coverage(module, args.data_dir)
        print(
            f"{module.name}: {result.status} "
            f"({len(result.verified)}/{len(result.required)} verified, "
            f"{len(result.provisional)} provisional)"
        )
        for table_id, reason in result.invalid:
            print(f"  invalid {table_id}: {reason}")
    return 0


def _parse_any(raw: Any, path: Path) -> tuple[str, Any]:
    if isinstance(raw, dict) and "entry" in raw:
        return "entry", parse_entry(raw, path).content
    table = parse_table(raw, path)
    return str(table.provenance), table.content


if __name__ == "__main__":
    raise SystemExit(main())
