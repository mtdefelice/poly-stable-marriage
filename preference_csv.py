"""Read two CSV ranking matrices into the matcher's ordered-list format."""

import csv


def _preferences(owner, partners, cells):
    by_rank = {}
    for partner, cell in zip(partners, cells):
        value = cell.strip()
        if not value or value.lower() == "null":
            continue
        if not value.isascii() or not value.isdecimal() or (rank := int(value)) == 0:
            raise ValueError(f"{owner!r}, column {partner!r}: expected a positive integer rank, got {cell!r}")
        if rank in by_rank:
            raise ValueError(f"{owner!r}: {by_rank[rank]!r} and {partner!r} share rank {rank}; ties are not supported")
        by_rank[rank] = partner
    return [by_rank[rank] for rank in sorted(by_rank)]


def _read_matrix(path, role):
    metadata = ["intern"] if role == "intern" else ["organization", "capacity"]
    rows = {}
    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        try:
            header = next(reader, [])
            if header[:len(metadata)] != metadata:
                raise ValueError(f"expected header starting with {','.join(metadata)!r}")
            partners = header[len(metadata):]
            seen = set()
            for name in partners:
                if name in seen:
                    raise ValueError(f"duplicate preference column {name!r}")
                seen.add(name)
            for row in reader:
                if len(row) != len(header):
                    raise ValueError(f"expected {len(header)} fields, got {len(row)}")
                owner = row[0]
                if owner in rows:
                    raise ValueError(f"duplicate {role} row {owner!r}")
                preferences = _preferences(owner, partners, row[len(metadata):])
                if role == "intern":
                    rows[owner] = preferences
                else:
                    capacity = row[1].strip()
                    if not capacity.isascii() or not capacity.isdecimal():
                        raise ValueError(f"{owner!r}: capacity must be a nonnegative integer, got {row[1]!r}")
                    rows[owner] = {"capacity": int(capacity), "preferences": preferences}
        except (csv.Error, ValueError) as error:
            raise ValueError(f"{path}:{max(1, reader.line_num)}: {error}") from error
    return seen, rows


def _check_columns(path, columns, other_path, rows):
    # Compare whole axes, not just ranked cells: an all-blank column still names a participant.
    for name in rows:
        if name not in columns:
            raise ValueError(f"{path}: missing column {name!r} for row in {other_path}")
    for name in columns:
        if name not in rows:
            raise ValueError(f"{path}: column {name!r} has no corresponding row in {other_path}")


def load_csv_problem(intern_path, organization_path):
    """Read UTF-8 intern and organization matrices, in that order."""
    org_columns, interns = _read_matrix(intern_path, "intern")
    intern_columns, organizations = _read_matrix(organization_path, "organization")
    _check_columns(intern_path, org_columns, organization_path, organizations)
    _check_columns(organization_path, intern_columns, intern_path, interns)
    return {"interns": interns, "organizations": organizations}
