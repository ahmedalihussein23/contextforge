"""CLI for building a selected, reviewable context bundle."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from .core import select_context


def main() -> None:
    parser = argparse.ArgumentParser(prog="contextforge", description="Select repository text context under a byte budget.")
    parser.add_argument("root", help="repository directory")
    parser.add_argument("--query", required=True, help="terms describing the task")
    parser.add_argument("--budget-bytes", type=int, required=True)
    parser.add_argument("--max-file-bytes", type=int, default=200_000)
    parser.add_argument("--ignore", action="append", default=[], help="glob to exclude; repeatable")
    parser.add_argument("--output", help="write JSON bundle to this path; default is stdout")
    args = parser.parse_args()
    try:
        result = select_context(args.root, args.query, args.budget_bytes,
                                max_file_bytes=args.max_file_bytes, ignore_patterns=args.ignore)
        rendered = json.dumps(result, indent=2, ensure_ascii=False)
        if args.output:
            Path(args.output).write_text(rendered + "\n", encoding="utf-8")
        else:
            print(rendered)
    except (OSError, ValueError) as exc:
        print(f"contextforge: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc

if __name__ == "__main__":
    main()
