"""CLI for mcp-tool-validator."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import validate_tool_args


def build_parser():
    p = argparse.ArgumentParser(
        prog="mcp-tool-validator",
        description="Validate tool arguments against a JSON Schema with recovery hints.",
    )
    p.add_argument("--schema", type=Path, required=True, help="JSON Schema file")
    p.add_argument("--arguments", type=Path, required=True, help="JSON arguments file")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        schema = json.loads(args.schema.read_text(encoding="utf-8"))
        arguments = json.loads(args.arguments.read_text(encoding="utf-8"))
        result = validate_tool_args(schema, arguments)
        print(json.dumps(result.to_dict(), indent=2))
        return 0 if result.valid else 1
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
