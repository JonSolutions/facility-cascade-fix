"""Command-line entry point: reassign-cli --scenario IN.json --out OUT.json"""
import argparse
import json

from .engine import resolve


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", required=True, help="absolute path to input scenario JSON")
    ap.add_argument("--out", required=True, help="absolute path to write result JSON")
    args = ap.parse_args()

    with open(args.scenario) as fh:
        scenario = json.load(fh)

    result = resolve(scenario)

    with open(args.out, "w") as fh:
        json.dump(result, fh)


if __name__ == "__main__":
    main()
