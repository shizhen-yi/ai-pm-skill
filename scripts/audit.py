"""Compare traceable rows in requirements, acceptance and rollout notes."""

import argparse
from collections import defaultdict
from fractions import Fraction
import json
from pathlib import Path
import re
import sys

ROW = re.compile(
    r"^(?:[-*]\s+)?((?:REQ|AC|REL|NFR|R)-[A-Z0-9][A-Z0-9._-]*)"
    r"\s+([^:：\n]{1,80})[:：]\s*(\S.*)$",
    re.I,
)
NUMBER = re.compile(r"([-+]?\d{1,40}(?:\.\d{1,40})?)\s*([A-Za-z%一-鿿]*)")
TIME = {
    "ms": 1,
    "毫秒": 1,
    "s": 1000,
    "秒": 1000,
    "min": 60000,
    "分钟": 60000,
    "h": 3600000,
    "小时": 3600000,
}
NAMES = ("prd", "acceptance", "release")


def parse(text, name):
    rows, malformed = {}, []
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = ROW.fullmatch(line)
        if match:
            ident, key, value = match.groups()
            token = (ident.upper(), key.strip().casefold())
            if token[1] and token not in rows:
                rows[token] = dict(value=value, evidence=f"{name}:{n}", text=raw)
                continue
        malformed.append(dict(evidence=f"{name}:{n}", text=raw))
    return dict(name=name, rows=rows, malformed=malformed)


def norm_value(value):
    match = NUMBER.fullmatch(value)
    if not match:
        return ("text", value)
    number, unit = match.groups()
    # Preserve dimensions and case for unknown units. MB and Mb differ.
    if unit in TIME:
        return ("duration", Fraction(number) * TIME[unit])
    return ("number", unit, Fraction(number))


def audit(items):
    issues = []
    if len(items) != 3:
        issues.append(dict(kind="document_set_incomplete", expected=list(NAMES)))
    values = defaultdict(list)
    for d in items:
        if not d["rows"]:
            issues.append(dict(kind="unstructured_input", document=d["name"]))
        for item in d["malformed"]:
            issues.append(dict(kind="malformed_or_duplicate", **item))
        for token, row in d["rows"].items():
            values[token].append(row)
    if items:
        base = items[0]["rows"]
        for d in items[1:]:
            rows = d["rows"]
            for source, target, missing, orphan in (
                (base, rows, "missing_requirement", "missing_property"),
                (rows, base, "orphan_id", "extra_property"),
            ):
                ids = {k[0] for k in target}
                reported = set()
                for ident, key in sorted(source.keys() - target.keys()):
                    if ident in reported:
                        continue
                    absent = ident not in ids
                    if absent:
                        reported.add(ident)
                    issues.append(
                        dict(
                            kind=missing if absent else orphan,
                            id=ident,
                            property=None if absent else key,
                            document=d["name"],
                            **source[(ident, key)],
                        )
                    )
    for (ident, key), rows in sorted(values.items()):
        if len({norm_value(r["value"]) for r in rows}) > 1:
            issues.append(dict(kind="contradiction", id=ident, property=key, values=rows))
    return dict(
        ok=not issues,
        issues=issues,
        documents=[d["name"] for d in items],
        compared_fields=len(values),
        counts=dict(issues=len(issues)),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__ + " One REQ-1 field: value per line.")
    p.add_argument(
        "files", nargs="*", help="three Markdown paths in PRD, acceptance, release order"
    )
    p.add_argument("--stdin", action="store_true", help="JSON array of three Markdown strings")
    p.add_argument("--json", action="store_true", help="machine-readable findings")
    args = p.parse_args()
    try:
        if args.stdin:
            if args.files:
                p.error("choose --stdin or three files")
            docs = json.load(sys.stdin)
            if (
                not isinstance(docs, list)
                or len(docs) != 3
                or not all(isinstance(x, str) for x in docs)
            ):
                p.error("expected [prd_text, acceptance_text, release_text]")
            items = [parse(doc, name) for doc, name in zip(docs, NAMES)]
        else:
            paths = [Path(f) for f in args.files]
            if len(paths) != 3 or len({f.resolve() for f in paths}) != 3:
                p.error("expected three distinct documents")
            items = [parse(f.read_text(encoding="utf-8-sig"), str(f)) for f in paths]
    except (OSError, ValueError, RecursionError) as error:
        p.error(str(error))
    report = audit(items)
    if args.json:
        print(json.dumps(report, ensure_ascii=False))
    else:
        print("Declared fields agree" if report["ok"] else "Review required")
        for issue in report["issues"]:
            print(issue["kind"], json.dumps(issue, ensure_ascii=False))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
