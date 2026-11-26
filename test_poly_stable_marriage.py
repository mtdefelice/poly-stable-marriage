import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from poly_stable_marriage import match


ROOT = Path(__file__).resolve().parent
EXAMPLE = ROOT / "examples" / "internships.json"


class MatchingTests(unittest.TestCase):
    def test_last_seat_is_not_final(self):
        problem = {
            "interns": {"A": ["X"], "B": ["X"]},
            "organizations": {"X": {"capacity": 1, "preferences": ["B", "A"]}},
        }
        self.assertEqual(match(problem), {"A": None, "B": "X"})

    def test_displace_worst_not_first_and_resume_at_next_choice(self):
        problem = {
            "interns": {"B": ["X"], "A": ["X", "Y"], "C": ["X"]},
            "organizations": {
                "X": {"capacity": 2, "preferences": ["C", "B", "A"]},
                "Y": {"capacity": 1, "preferences": ["A"]},
            },
        }
        proposals = []
        self.assertEqual(match(problem, trace=proposals.append), {"B": "X", "A": "Y", "C": "X"})
        self.assertEqual(len(proposals), 4)  # A must not propose to X twice.

    def test_names_can_overlap_and_only_mutual_choices_count(self):
        problem = {
            "interns": {"X": ["closed", "Y"], "A": ["Y", "X"], "B": []},
            "organizations": {
                "closed": {"capacity": 0, "preferences": ["X"]},
                "Y": {"capacity": 2, "preferences": ["X"]},
                "X": {"capacity": 1, "preferences": ["A"]},
            },
        }
        self.assertEqual(match(problem), {"X": "Y", "A": "X", "B": None})

    def test_invalid_inputs_identify_the_party(self):
        for prefs, capacity, org_prefs, message in [
            (["X", "X"], 1, [], "intern 'A': duplicate"),
            (["missing"], 1, [], "intern 'A': unknown"),
            (["X"], 1, ["missing"], "organization 'X': unknown"),
            ([], -1, [], "organization 'X': capacity"),
            ([], True, [], "organization 'X': capacity"),
            ("X", 1, [], "intern 'A': preferences"),
        ]:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                match({"interns": {"A": prefs}, "organizations": {
                    "X": {"capacity": capacity, "preferences": org_prefs},
                }})

    def test_small_markets_have_no_blocking_pair(self):
        # Include one-sided rankings, vacancies, ties in neither ranking, and exhausted lists.
        def rankings(names):
            return [list(p) for k in range(len(names) + 1) for p in itertools.permutations(names, k)]

        for a, b in itertools.product(rankings("XY"), repeat=2):
            for x, y in itertools.product(rankings("AB"), repeat=2):
                for cap_x in (0, 1, 2):
                    prefs = {"A": a, "B": b}
                    orgs = {"X": {"capacity": cap_x, "preferences": x},
                            "Y": {"capacity": 1, "preferences": y}}
                    result = match({"interns": prefs, "organizations": orgs})
                    self.assertEqual(result.keys(), prefs.keys())
                    for org, spec in orgs.items():
                        held = [i for i, choice in result.items() if choice == org]
                        ranking = spec["preferences"]
                        self.assertLessEqual(len(held), spec["capacity"])
                        for i in held:
                            self.assertIn(org, prefs[i])
                            self.assertIn(i, ranking)
                        for i in ranking:
                            if org not in prefs[i]:
                                continue
                            current = result[i]
                            if current is not None and prefs[i].index(current) <= prefs[i].index(org):
                                continue
                            org_would_accept = len(held) < spec["capacity"] or any(
                                ranking.index(i) < ranking.index(other) for other in held
                            )
                            self.assertFalse(org_would_accept, (i, org, prefs, orgs, result))


class CliTests(unittest.TestCase):
    def cli(self, *args, stdin=None, env=None):
        return subprocess.run([sys.executable, str(ROOT / "poly-stable-marriage.py"), *args],
                              input=stdin, capture_output=True, encoding="utf-8", env=env, timeout=5)

    def test_file_and_stdin_with_trace_produce_same_json(self):
        file = self.cli(str(EXAMPLE), "--format", "json")
        pipe = self.cli("-", "--format", "json", "--verbose", stdin=EXAMPLE.read_text())
        self.assertEqual(file.returncode, 0, file.stderr)
        self.assertEqual(pipe.returncode, 0, pipe.stderr)
        self.assertEqual(pipe.stdout, file.stdout)
        self.assertEqual(json.loads(file.stdout), {"Ada": "Beacon", "Ben": "Atlas", "Cy": "Atlas", "Dee": None})
        self.assertEqual(file.stderr, "")
        self.assertIn("displaced", pipe.stderr)

    def test_utf8_stdin_ignores_process_encoding(self):
        run = self.cli("-", "--format", "json", stdin='{"interns":{"Zoë":[]},"organizations":{}}',
                       env={**os.environ, "PYTHONIOENCODING": "latin-1"})
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout), {"Zoë": None})

    def test_excessive_json_nesting_is_an_input_error(self):
        run = self.cli("-", stdin="[" * 2000 + "]" * 2000)
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stdout, "")
        self.assertIn("stdin:", run.stderr)
        self.assertNotIn("Traceback", run.stderr)

    def test_duplicate_json_key_fails_without_partial_results(self):
        bad = '{"interns":{"A":[],"A":[]},"organizations":{}}'
        run = self.cli("-", stdin=bad)
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stdout, "")
        self.assertIn("duplicate JSON key 'A'", run.stderr)

    def test_seeded_demo_is_reproducible(self):
        args = ("--demo", "--seed", "7", "--verbose")
        a, b = self.cli(*args), self.cli(*args)
        self.assertEqual((a.returncode, b.returncode), (0, 0))
        self.assertEqual((a.stdout, a.stderr), (b.stdout, b.stderr))
        self.assertIn(": unmatched", a.stdout)


if __name__ == "__main__":
    unittest.main()
