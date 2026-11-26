"""Command-line interface for the intern-proposing stable matcher."""

import argparse
import json
import random
import sys

from poly_stable_marriage import match
from preference_csv import load_csv_problem


def demo(seed):
    rng = random.Random(seed)
    interns = ["Ada", "Ben", "Cy", "Dee", "Eli"]
    capacities = {"Atlas": 2, "Beacon": 1, "Cedar": 1}
    orgs = list(capacities)
    return {
        "interns": {name: rng.sample(orgs, len(orgs)) for name in interns},
        "organizations": {
            org: {"capacity": capacity, "preferences": rng.sample(interns, len(interns))}
            for org, capacity in capacities.items()
        },
    }


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def load_problem(stream):
    text = stream.read().decode("utf-8")
    try:
        return json.loads(text, object_pairs_hook=unique_fields)
    except RecursionError as error:
        raise ValueError("JSON input is nested too deeply") from error


def main():
    parser = argparse.ArgumentParser(description="Match interns to organizations with limited seats.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("input", nargs="?", metavar="FILE", help="UTF-8 JSON input; use - for stdin")
    source.add_argument("--demo", action="store_true", help="generate a random example instead")
    source.add_argument("--csv", nargs=2, metavar=("INTERNS_CSV", "ORGANIZATIONS_CSV"),
                        help="read intern rankings and organization capacities/rankings from two CSV files")
    parser.add_argument("--seed", type=int, help="integer random seed for --demo")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="result format (default: text)")
    parser.add_argument("--verbose", action="store_true", help="write proposal decisions to stderr")
    args = parser.parse_args()
    if args.seed is not None and not args.demo:
        parser.error("--seed requires --demo")

    try:
        if args.demo:
            problem = demo(args.seed)
        elif args.csv:
            problem = load_csv_problem(*args.csv)
        elif args.input == "-":
            problem = load_problem(sys.stdin.buffer)
        else:
            with open(args.input, "rb") as stream:
                problem = load_problem(stream)
        trace = (lambda line: print(line, file=sys.stderr)) if args.verbose else None
        assignments = match(problem, trace=trace)
    except (OSError, ValueError) as error:
        source_name = "CSV input" if args.csv else ("stdin" if args.input == "-" else args.input)
        parser.exit(2, f"{parser.prog}: {source_name}: {error}\n")

    if args.format == "json":
        print(json.dumps(assignments, indent=2))
    elif not assignments:
        print("No interns to match.")
    else:
        for intern, org in assignments.items():
            status = "unmatched" if org is None else f"assigned to {org}"
            print(f"{intern}: {status}")


if __name__ == "__main__":
    main()
