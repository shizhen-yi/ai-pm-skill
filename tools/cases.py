"""Inspect captured answers or rebuild their self-contained reader. No model calls."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evals.checks.blind import runtime, runtime_id
from evals.checks.core import check

BASE = ROOT / "examples" / "field-test"
PAGE = BASE / "index.html"
TEMPLATE = ROOT / "tools" / "reader.html.in"
TOKEN = "__RUNS_JSON__"


def read(name):
    return json.loads((BASE / name).read_text(encoding="utf-8"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_answer(text, expected):
    require(text.strip() and hashlib.sha256(text.encode()).hexdigest() == expected,
            "missing or changed answer")


def draft_id(directory):
    files = runtime("M4")
    files["SKILL.md"] = (ROOT / "evals" / "history" / directory / "SKILL.md.txt").read_bytes()
    return hashlib.sha256(b"".join(k.encode() + b"\0" + v + b"\0"
                                   for k, v in sorted(files.items()))).hexdigest()


def records():
    check()
    book = read("runs.json")
    probe = read("discovery.json")
    draft = read("draft2.json")
    translations = read("translations.json")
    ids = [f"{n:02d}" for n in range(1, 9)]
    versions = {"M3": runtime_id("M3"), "M4": runtime_id("M4"),
                "preview": draft_id("m4-preview")}
    require(book["runtime_sha256"] == versions, "runtime mismatch")
    require(draft["runtime_sha256"] == draft_id("m4-draft2"), "draft mismatch")
    require(probe["runtime_sha256"] == versions["M4"], "probe mismatch")
    require([c["id"] for c in book["cases"]] == ids, "case sequence mismatch")
    require(set(draft["outputs"]) == set(ids) == set(translations), "missing case")
    for c in book["cases"]:
        case_id = c["id"]
        keys = set(versions) | ({"repeat"} if case_id == "03" else set())
        require(set(c["outputs"]) == set(c["answer_sha256"]) == keys, "missing run")
        for k, answer in c["outputs"].items():
            verify_answer(answer, c["answer_sha256"][k])
        c["draft2"] = draft["outputs"][case_id]
        c["translation"] = translations[case_id]
        require(all(c["translation"][k].strip() for k in ("prompt", "answer")), "empty translation")
    require([c["id"] for c in probe["cases"]] == ["01", "03", "05", "09"], "missing probe")
    for case in probe["cases"]:
        verify_answer(case["answer"], case["answer_sha256"])
    return book


def encode(book):
    raw = json.dumps(book, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")


def page(book):
    template = TEMPLATE.read_text(encoding="utf-8")
    require(template.count(TOKEN) == 1, "expected exactly one data slot")
    return template.replace(TOKEN, encode(book)).encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for command in ("show", "prompt"):
        commands.add_parser(command).add_argument("case", choices=[f"{i:02d}" for i in range(1, 9)])
    commands.add_parser("build")
    commands.add_parser("check")
    args = parser.parse_args()
    book = records()
    if args.action in ("show", "prompt"):
        case = next(c for c in book["cases"] if c["id"] == args.case)
        if args.action == "prompt":
            sys.stdout.write(book["prefix"] + case["prompt"])
        else:
            print(case["prompt"], case["outputs"]["M4"], case["note"]["en"],
                  case["note"]["zh"], sep="\n\n")
        return
    output = page(book)
    if args.action == "build":
        PAGE.write_bytes(output)
    require(PAGE.read_bytes() == output, "stale reader: run python3 -B tools/cases.py build")
    print("OK · 8 comparisons · 3 unnamed prompts · 1 transfer case · offline reader")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError) as error:
        sys.exit(str(error))
