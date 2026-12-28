"""Read a JSON allocation from a file or stdin; write exact JSON to stdout."""
import argparse
import json
import sys
from . import allocate, __version__


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", default="-", help="JSON file, or - for stdin")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args()
    try:
        if args.input == "-":
            data = json.load(sys.stdin)
        else:
            with open(args.input, encoding="utf-8") as file:
                data = json.load(file)
        if not isinstance(data, dict) or set(data) != {"totals", "weights"}:
            raise ValueError("Expected an object with exactly totals and weights")
        if not isinstance(data["totals"], list) or not isinstance(data["weights"], list):
            raise ValueError("totals and weights must be arrays")
        result = allocate(data["totals"], data["weights"])
        print(json.dumps({"shares": result.shares, "column_totals": result.column_totals,
                          "exact_column_totals": [str(q) for q in result.exact_column_totals]}, indent=2))
    except (OSError, ValueError, TypeError, ArithmeticError) as error:
        print(f"penny-matrix: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
