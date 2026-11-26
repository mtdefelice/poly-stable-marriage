"""Intern-proposing deferred acceptance with strict, possibly incomplete rankings."""

from collections import deque
from collections.abc import Callable
from heapq import heappush, heapreplace


def _require_fields(value, fields, label):
    if not isinstance(value, dict):
        raise ValueError(f"{label}: expected an object")
    missing = fields - value.keys()
    if missing:
        raise ValueError(f"{label}: missing field {min(missing)!r}")
    for field in value:
        if field not in fields:
            raise ValueError(f"{label}: unexpected field {field!r}")


def _check_names(group, label):
    if not isinstance(group, dict):
        raise ValueError(f"{label}: expected an object keyed by name")
    for name in group:
        if not isinstance(name, str) or not name.strip() or not name.isprintable():
            raise ValueError(f"{label}: expected a nonblank printable name, got {name!r}")


def _check_preferences(preferences, candidates, label):
    if not isinstance(preferences, list):
        raise ValueError(f"{label}: preferences must be a list, best first")
    seen = set()
    for name in preferences:
        if not isinstance(name, str) or name not in candidates:
            raise ValueError(f"{label}: unknown preference {name!r}")
        if name in seen:
            raise ValueError(f"{label}: duplicate preference {name!r}; ties are not supported")
        seen.add(name)


def match(problem: dict, *, trace: Callable[[str], None] | None = None) -> dict[str, str | None]:
    """Return an organization or None for every intern, in input order.

    problem has two mappings: interns (name to best-first list of organizations)
    and organizations (name to capacity and best-first preferences). An omitted
    partner is unacceptable. Raise ValueError for invalid input, without mutating
    it. If supplied, trace receives a message for each proposal and its outcome.
    """
    _require_fields(problem, {"interns", "organizations"}, "input")
    interns = problem["interns"]
    organizations = problem["organizations"]
    _check_names(interns, "interns")
    _check_names(organizations, "organizations")
    for intern, preferences in interns.items():
        _check_preferences(preferences, organizations, f"intern {intern!r}")

    ranks = {}
    for org, spec in organizations.items():
        label = f"organization {org!r}"
        _require_fields(spec, {"capacity", "preferences"}, label)
        if type(spec["capacity"]) is not int or spec["capacity"] < 0:
            raise ValueError(f"{label}: capacity must be a nonnegative integer")
        _check_preferences(spec["preferences"], interns, label)
        ranks[org] = {name: rank for rank, name in enumerate(spec["preferences"])}

    assignments = dict.fromkeys(interns)
    pending = deque(interns)
    # Iterators survive displacement: each listed pair is tried at most once.
    choices = {intern: iter(preferences) for intern, preferences in interns.items()}
    held = {org: [] for org in organizations}
    while pending:
        intern = pending.popleft()
        for org in choices[intern]:
            capacity = organizations[org]["capacity"]
            rank = ranks[org].get(intern)
            seats = held[org]
            # Lower ranks are better; negation puts the worst incumbent at the root.
            if rank is None or capacity == 0 or (len(seats) == capacity and rank > -seats[0][0]):
                if trace is not None:
                    trace(f"{intern} -> {org}: rejected")
                continue
            if len(seats) < capacity:
                heappush(seats, (-rank, intern))
                if trace is not None:
                    trace(f"{intern} -> {org}: held")
            else:
                _, displaced = heapreplace(seats, (-rank, intern))
                assignments[displaced] = None
                pending.append(displaced)
                if trace is not None:
                    trace(f"{intern} -> {org}: held; displaced {displaced}")
            assignments[intern] = org
            break
    return assignments
