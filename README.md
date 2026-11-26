# Poly-stable marriage: matching interns to organizations

Assign each intern to at most one organization, and each organization up to its
seat capacity. Both sides rank acceptable partners. The program uses
intern-proposing [deferred acceptance](https://en.wikipedia.org/wiki/Stable_marriage_problem#Different_sized_sets):
organizations can replace a tentative match with someone they prefer, even
after all seats are full.

## Quick start

From the repository root, with **Python 3.10 or later**:

```sh
python3 poly-stable-marriage.py examples/internships.json
# Same market, read from two spreadsheets exported as CSV:
python3 poly-stable-marriage.py --csv examples/interns.csv examples/organizations.csv
```

```text
Ada: assigned to Beacon
Ben: assigned to Atlas
Cy: assigned to Atlas
Dee: unmatched
```

[The complete input](examples/internships.json) has four interns and three seats.
Atlas initially holds Ada and Ben. When Cy applies, Atlas prefers Cy to Ada,
so it keeps Ben and Cy. Ada then tries her second choice, Beacon, which
prefers her to Dee. Dee has no remaining choice. Add `--verbose` to see each
proposal without changing the final report.

## Input contract

### JSON

Provide a UTF-8 JSON object with exactly two fields:

- `interns`: an object mapping each intern's name to an array of organization
  names, **best choice first**.
- `organizations`: an object mapping each organization name to an object with
  `capacity` (a nonnegative integer) and `preferences` (an array of intern
  names, best first). A zero-capacity organization accepts nobody.

Names are case-sensitive, printable, nonblank strings. They must be unique
within each side; an intern and an organization may have the same name. Each
list may be empty or incomplete, but cannot contain ties, duplicates, or
unknown names. **Unlisted means unacceptable**, even if a seat is vacant.
Empty markets are valid. The CLI rejects duplicate JSON keys when decoding input.

### Paired CSV matrices

Use `--csv INTERNS_CSV ORGANIZATIONS_CSV`. Each **row belongs to the party doing
the ranking**. The [intern sheet](examples/interns.csv) starts with `intern`,
followed by one column per organization. The
[organization sheet](examples/organizations.csv) starts with `organization,capacity`,
followed by one column per intern. Capacity is a nonnegative whole number of seats.

- A rank is a positive integer; smaller is better. Rank **within a row**: `2,8`
  expresses the same order as `1,2`. Ties (including `1` and `01` in one row),
  zero, negatives, and fractional ranks are errors.
- A blank cell or `null` means **unacceptable**, not last choice. Whitespace
  around ranks and the case of `null` are ignored. A row with no ranks is valid.
  Only pairs ranked by **both** sides can match.
- Include every participant exactly once as a row and once as a preference
  column on the opposite sheet, even if unranked. Names match exactly; column
  order does not matter. Results follow intern row order.
- Export comma-delimited UTF-8 CSV (a leading BOM is accepted). Quote names
  containing commas. Keep empty trailing cells so every row has the header's width.

**A vacancy with an unmatched intern.** Try the larger six-intern market:

```sh
python3 poly-stable-marriage.py --csv examples/vacancy/interns.csv examples/vacancy/organizations.csv --verbose
```

Atlas keeps Ben and Cy. Ada moves to Beacon, displacing Dee, who joins Eli at
Cedar. Fay ranks only Delta, but Delta leaves Fay unranked. Even with six seats
for six interns, Fay stays unmatched and Delta's seat stays open.

## CLI and output

```sh
python3 poly-stable-marriage.py --help
python3 poly-stable-marriage.py - --format json < examples/internships.json
python3 poly-stable-marriage.py --demo --seed 7 --verbose
```

Choose one input: a JSON filename, `-` for JSON on stdin, `--csv` with the two
filenames, or `--demo` for generated rankings.
`--seed` applies only to the demo; reuse the seed and Python version to replay
it. File and stdin inputs need no seed.

The default report is plain text, one line per intern in input order. With no
interns it prints `No interns to match.` instead. With `--format json`, stdout
is an object mapping every intern to an organization name or `null` for
unmatched (an empty object if there are no interns). `--verbose` writes only
to stderr. An unmatched
intern is a successful outcome (exit 0). Invalid arguments or input produce a
diagnostic on stderr and exit 2 instead of a partial assignment.

## Matching guarantee

An organization ranks interns individually: it prefers filling a vacancy with
an acceptable applicant and otherwise prefers replacing a lower-ranked intern
with a higher-ranked one. The result is **stable**: no intern prefers a
mutually acceptable organization to their assignment (or to being unmatched)
where that organization has a vacancy or would replace an incumbent for them.
Under these assumptions, intern-proposing deferred acceptance gives each intern
their best assignment among stable outcomes. It does not maximize a total
score or accommodate ties, couples, or preferences over groups of interns.

Each intern advances through their list at most once, including after being
displaced. An organization keeps its least-preferred held intern at the front
of a heap, so deciding whom to replace does not require scanning all seats.

## Python API and development

```python
import json
from pathlib import Path

from poly_stable_marriage import match

problem = json.loads(Path("examples/internships.json").read_text(encoding="utf-8"))
assignments = match(problem)  # dict of intern -> organization or None
```

API callers control JSON decoding. Plain `json.loads` keeps the last value for
a repeated key; `match` cannot detect duplicates once it receives a dictionary.
Use the CLI for duplicate-key checking when reading external JSON.

`match` does not modify its input or print. Invalid data raises `ValueError`.
Pass `trace=print` (or another one-argument callable) to observe proposals.

Run the tests with `python3 -m unittest -v test_poly_stable_marriage`.
The CLI, API, and tests use only the Python standard library: **no install,
virtual environment, or uv is required**. If you already use uv, the equivalent
quick start is `uv run --no-project --python 3.10 poly-stable-marriage.py examples/internships.json`.
