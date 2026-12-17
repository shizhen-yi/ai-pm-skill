"""Ask only unresolved questions or keep versioned decisions in the current project."""

import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

STORE = Path(".ai-pm")
LIMIT = 65536
IGNORE = b"*\n"
ID = re.compile("[a-z0-9][a-z0-9_-]{0,47}")


def check(ok, error):
    if not ok:
        raise ValueError(error)


def unique(items):
    check(len(items) == len(dict(items)), "duplicate JSON key")
    return dict(items)


def decode(data):
    check(len(data) <= LIMIT, "record too large")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique)


def text(value):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 4000


def questions(items):
    """Branch order is supplied by the caller. Ignore resolved gates on later turns."""
    check(isinstance(items, list), "expected an array of questions")
    seen = set()
    for q in items:
        keys = {"ask", "yes", "no"}
        check(
            isinstance(q, dict) and keys <= q.keys() <= keys | {"answer"},
            "each question needs ask, yes, no and optional answer",
        )
        check(all(text(v) for v in q.values()), "use nonempty question fields")
        key = q["ask"].strip().casefold()
        check(key not in seen, "duplicate question")
        seen.add(key)
        check(q["yes"].strip().casefold() != q["no"].strip().casefold(), "identical branches")
    return [q for q in items if "answer" not in q]


def validate(s):
    required = {"decision", "source", "revisit"}
    check(
        isinstance(s, dict)
        and required <= s.keys() <= required | {"facts", "pending", "questions"},
        "supply decision, source, revisit and optional facts, pending, questions",
    )
    check(all(text(s[k]) for k in required), "decision, source and revisit must be nonempty")
    for key in ("facts", "pending"):
        values = s.get(key, [])
        check(
            isinstance(values, list) and all(text(x) for x in values), "expected text array " + key
        )
    questions(s.get("questions", []))


def read_file(path):
    check(
        not path.is_symlink() and path.is_file() and path.stat().st_nlink == 1,
        "refusing link or unexpected file",
    )
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    check(len(raw) <= LIMIT, "file too large")
    return raw


def directory(path):
    check(not path.is_symlink(), "refusing linked directory")
    if not path.exists():
        return False
    check(path.is_dir(), "expected directory")
    return True


def topics():
    if not directory(STORE):
        return []
    check(read_file(STORE / ".gitignore") == IGNORE, "expected a private journal directory")
    names = []
    for p in STORE.iterdir():
        if p.name == ".gitignore":
            continue
        check(ID.fullmatch(p.name) and directory(p), "unexpected journal path")
        names.append(p.name)
    return sorted(names)


def history(topic):
    check(bool(ID.fullmatch(topic)), "use a short lowercase project key")
    if topic not in topics():
        return [], None
    folder = STORE / topic
    files = sorted(p for p in folder.iterdir() if not p.name.startswith(".write-"))
    previous = None
    rows = []
    for version, path in enumerate(files, 1):
        check(path.name == f"{version:08}.json", "missing or unexpected revision")
        raw = read_file(path)
        row = decode(raw)
        check(
            isinstance(row, dict)
            and set(row) == {"topic", "version", "previous", "utc", "state"}
            and row["version"] == version
            and row["topic"] == topic
            and row["previous"] == previous
            and text(row["utc"]),
            "inconsistent history",
        )
        validate(row["state"])
        rows.append(row)
        previous = hashlib.sha256(raw).hexdigest()
    return rows, previous


def save(topic, base, state):
    validate(state)
    rows, previous = history(topic)
    check(base == len(rows), "stale base, read the latest version and reconcile first")
    check(not rows or rows[-1]["state"] != state, "unchanged decision")
    row = dict(
        topic=topic,
        version=base + 1,
        previous=previous,
        utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        state=state,
    )
    raw = (json.dumps(row, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    check(len(raw) <= LIMIT, "record too large")
    if not directory(STORE):
        STORE.mkdir(mode=0o700)
        with (STORE / ".gitignore").open("xb") as guard:
            guard.write(IGNORE)
    folder = STORE / topic
    if not directory(folder):
        folder.mkdir(mode=0o700)
    # Publish a complete revision without replacing an existing file on competing writes.
    with tempfile.NamedTemporaryFile(dir=folder, prefix=".write-", delete=False) as temp:
        try:
            temp.write(raw)
            temp.flush()
            os.fsync(temp.fileno())
            temp.close()
            path = folder / f"{base+1:08}.json"
            os.link(temp.name, path)
        finally:
            Path(temp.name).unlink(missing_ok=True)
    return dict(topic=topic, version=base + 1, file=path.as_posix())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    ask = sub.add_parser("ask", help="stdin JSON array of {ask,yes,no,answer?} in priority order")
    ask.add_argument("--limit", type=int, default=1, choices=[1, 2])
    sub.add_parser("list", help="list local topic keys only")
    show = sub.add_parser("show", help="read the latest decision or the entire history")
    show.add_argument("topic")
    show.add_argument("--history", action="store_true")
    put = sub.add_parser(
        "save",
        help="append a complete snapshot from JSON stdin",
        description='stdin {"decision":"...", "source":"...", "revisit":"...", '
        '"facts":[], "pending":[], "questions":[]}. Only the first three are required.',
    )
    put.add_argument("topic")
    put.add_argument("--base", type=int, required=True, help="current revision, 0 for a new topic")
    args = p.parse_args()
    if args.command == "ask":
        remaining = questions(decode(sys.stdin.buffer.read(LIMIT + 1)))
        return dict(next=remaining[: args.limit], unresolved=len(remaining))
    if args.command == "list":
        return topics()
    if args.command == "save":
        return save(args.topic, args.base, decode(sys.stdin.buffer.read(LIMIT + 1)))
    rows, _ = history(args.topic)
    check(rows, "no saved decision in this project")
    return rows if args.history else rows[-1]


if __name__ == "__main__":
    try:
        print(json.dumps(main(), ensure_ascii=False, indent=2))
    except (ValueError, OSError, RecursionError) as error:
        sys.exit("journal: " + str(error))
