"""Verify the two-condition workflow study, reproduce scores or render an offline reader."""

from collections import Counter
from hashlib import sha256
import argparse
import json
import re
from pathlib import Path
from textwrap import indent
from statistics import mean, median
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evals.checks.blind import runtime, runtime_id
from tools.paired import encode, require

BASE = ROOT / "evals/workflow"
ARMS = ("plain", "M6")
PINS = {
    "protocol": "64fae225389c88f0105bc0cb8368e79258d819d1143253c64397a93aee8cb5f3",
    "key": "b8a5cc1555b4d15e71f4b0034450a0521345afadce11854ade6a8afa13169ca8",
    "M6": "453f270292709ffbe12549e415274b8dc397831aa5db8fda3484faccaff9af72",
}


def sha(raw):
    return sha256(raw).hexdigest()


def read():
    manifest = json.loads((BASE / "manifest.json").read_bytes())
    require(set(manifest) == {"protocol", "key", "records", "A", "B", "handoffs"}, "missing data")
    data = {}
    for key, h in manifest.items():
        raw = (BASE / (key + ".json")).read_bytes()
        require(sha(raw) == h == PINS.get(key, h), "changed " + key)
        data[key] = json.loads(raw)
    return data


def prompt(plan, case, arm, n, first=""):
    text = (
        plan["prefix"][arm].replace("{entry}", runtime("M6")["SKILL.md"].decode()) + plan["shared"]
    )
    if n and case["mode"] == "interview":
        text += plan["history"].format(user=case["turns"][0], reply=first)
    return text + plan["current"] + case["turns"][n]


def blind(text):
    text = re.sub(
        r"\[[^\]\n]*\]\([^)\n]*(?:\.json|\.md|\.txt)[^)\n]*\)", "[record]", text, flags=re.I
    )
    return re.sub(
        r"(?i)(?:`?[\w.\-/]+?\.(?:json|md|txt|yaml|jsonl|csv)\b`?|\.ai-pm(?:/[\w._/-]+)?|ai-pm|journal\.py|audit\.py|calc\.py|\bM6\b)",
        "[record]",
        text,
    )


def packet(data, judge):
    by = {j["job"]: j for j in data["key"]["jobs"]}
    cases = {q["id"]: q for q in data["protocol"]["cases"]}
    order = data["key"]["order"]
    grouped = {}
    for k in (order if judge == "A" else reversed(order)):
        j = by[k]
        q = cases[j["id"]]
        row = grouped.setdefault(
            j["id"], dict(turns=q["turns"], criteria=q["criteria"], responses=[])
        )
        row["responses"].append(
            dict(code=j[judge], answers=[blind(r["answer"]) for r in data["records"][k]])
        )
    return list(grouped.values())


def assemble(data):
    plan, key, records = (data[k] for k in ("protocol", "key", "records"))
    require(runtime_id("M6") == PINS["M6"] == plan["runtime"], "different skill")
    cases = {q["id"]: q for q in plan["cases"]}
    require(list(cases) == [f"{n:02}" for n in range(1, 9)], "different cases")
    jobs = key["jobs"]
    expected = [(k, a, n) for k in cases for a in ARMS for n in (1, 2)]
    require(
        Counter((j["id"], j["arm"], j["repeat"]) for j in jobs) == Counter(expected), "assignment"
    )
    require(len(set(j[k] for j in jobs for k in ("job", "A", "B"))) == 96, "duplicate code")
    require(
        set(records) == {j["job"] for j in jobs} == set(key["order"]) and len(key["order"]) == 32,
        "records",
    )
    for k in "AB":
        require({j[k] for j in jobs} == set(data[k]), "review codes")
    follow = data["handoffs"]
    mapping = follow["mapping"]
    require(
        sha(encode(mapping)) == "7497609983248ae8324d47e739900902c9b050c44f227f854d9aff331675d6ba",
        "file review IDs",
    )
    require(
        set(mapping["order"])
        == set(mapping["codes"])
        == {j["job"] for j in jobs if j["id"] in ("07", "08")},
        "wrong files",
    )
    for tag in "CD":
        require({v[tag] for v in mapping["codes"].values()} == set(follow[tag]), "file judge")
    rows = []
    for j in jobs:
        q = cases[j["id"]]
        calls = records[j["job"]]
        require(len(calls) == len(q["turns"]) and len(q["criteria"]) == 5, "task shape")
        for n, call in enumerate(calls):
            source = prompt(plan, q, j["arm"], n, calls[0]["answer"])
            require(sha(source.encode()) == call["input_sha256"], "prompt drift")
            require(sha(call["answer"].encode()) == call["visible_sha256"], "answer drift")
            require(
                call["redacted"] or call["answer_sha256"] == call["visible_sha256"],
                "unexplained edit",
            )
            require(call["seconds"] >= 0, "negative time")
        ratings = {k: data[k][j[k]] for k in "AB"}
        for score in ratings.values():
            require(re.fullmatch("[01]{5}", score["bits"]) and score["note"].strip(), "bad review")
            require(all(c["answer"] for c in calls) or "1" not in score["bits"], "missing answer")
        separate = {}
        if j["job"] in mapping["codes"]:
            for judge, code in mapping["codes"][j["job"]].items():
                review = follow[judge][code]
                require(
                    re.fullmatch("[01]{5}", review["bits"]) and review["note"].strip(),
                    "invalid file score",
                )
                separate[judge] = review
        rows.append(
            dict(
                handoff=separate,
                id=j["id"],
                mode=q["mode"],
                arm=j["arm"],
                attempt=j["repeat"],
                ratings=ratings,
                points=mean(s["bits"].count("1") for s in ratings.values()),
                calls=calls,
                seconds=round(sum(c["seconds"] for c in calls), 2),
            )
        )
    return rows


def disk(row):
    first, second = row["calls"]

    def content(call):
        return {
            k: v for k, v in call["delta"].items() if not k.endswith(".gitignore") and v.strip()
        }

    start = content(first)
    update = content(second)
    after = {**start, **update}
    for name in second["missing"]:
        after.pop(name, None)
    return dict(
        first=bool(start),
        update=bool(update),
        original_copy=bool(start) and all(v in after.values() for v in start.values()),
    )


def summarize(rows):
    by_case = {}
    for key in sorted({r["id"] for r in rows}):
        by_case[key] = {
            k: mean(r["points"] for r in rows if r["id"] == key and r["arm"] == k) for k in ARMS
        }
    d = [q["M6"] - q["plain"] for q in by_case.values()]
    loo = [(sum(d) - x) / (len(d) - 1) for x in d]
    agreed = sum(
        x == y for r in rows for x, y in zip(r["ratings"]["A"]["bits"], r["ratings"]["B"]["bits"])
    )
    out = dict(
        cases=by_case,
        arms={},
        agreed=agreed,
        checks=len(rows) * 5,
        wins=sum(x > 0 for x in d),
        ties=d.count(0),
        losses=sum(x < 0 for x in d),
        gap=mean(d),
        omit_one=[min(loo), max(loo)],
    )
    for arm in ARMS:
        part = [r for r in rows if r["arm"] == arm]
        files = [disk(r) for r in part if r["mode"] == "memory"]
        calls = [c for r in part for c in r["calls"]]
        out["arms"][arm] = dict(
            points=sum(r["points"] for r in part),
            maximum=len(part) * 5,
            rounds=[sum(r["points"] for r in part if r["attempt"] == n) for n in (1, 2)],
            judges={k: sum(r["ratings"][k]["bits"].count("1") for r in part) for k in "AB"},
            modes={
                k: sum(r["points"] for r in part if r["mode"] == k)
                for k in ("interview", "calculation", "audit", "memory")
            },
            handoff_points=sum(
                mean(s["bits"].count("1") for s in r["handoff"].values())
                for r in part
                if r["handoff"]
            ),
            files={k: sum(f[k] for f in files) for k in files[0]},
            calls=len(calls),
            median_seconds=round(median(r["seconds"] for r in part), 2),
            commands=sum(c["commands"] for c in calls),
            script_traces={
                k: sum(any(k in c["methods"] for c in r["calls"]) for r in part)
                for k in ("calc", "audit", "journal")
            },
        )
    return out


def html(cases, rows, results):
    shown = [dict(r, calls=[dict(c, masked=blind(c["answer"])) for c in r["calls"]]) for r in rows]
    obj = dict(cases=cases, rows=shown, results=results)
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    raw = raw.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    template = Path(__file__).with_suffix(".html.in").read_text(encoding="utf-8")
    require(template.count("__STUDY__") == 1, "data slot")
    require(template.count("__BUDGET__") == 1, "budget slot")
    budget = Path(__file__).with_name("review_budget.js").read_text(encoding="utf-8")
    template = template.replace("__BUDGET__", indent(budget.rstrip(), " " * 8))
    return template.replace("__STUDY__", raw).encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--html", type=Path, help="new path for a self-contained page")
    group.add_argument("--case", choices=[f"{n:02}" for n in range(1, 9)])
    group.add_argument("--packet", choices=("A", "B", "C", "D"))
    group.add_argument("--json", action="store_true")
    args = parser.parse_args()
    data = read()
    rows = assemble(data)
    result = summarize(rows)
    require(result == json.loads((BASE / "results.json").read_bytes()), "totals drift")
    cases = data["protocol"]["cases"]
    if args.html:
        with args.html.open("xb") as f:
            f.write(html(cases, rows, result))
    elif args.case:
        print(
            encode(
                dict(
                    task=next(q for q in cases if q["id"] == args.case),
                    responses=[r for r in rows if r["id"] == args.case],
                )
            ).decode()
        )
    elif args.packet:
        items = (
            packet(data, args.packet)
            if args.packet in "AB"
            else artifact_packet(data, data["handoffs"]["mapping"], args.packet)
        )
        sys.stdout.buffer.write(encode(items))
    elif args.json:
        sys.stdout.buffer.write(encode(result))
    else:
        for k, v in result["arms"].items():
            print(
                k,
                v["points"],
                "/",
                v["maximum"],
                v["modes"],
                v["files"],
                "separate file review",
                v["handoff_points"],
                "/ 20",
            )
        print("M6 wins / ties / losses", result["wins"], result["ties"], result["losses"])
        print("Agreement", result["agreed"], "/", result["checks"])


def artifact_packet(data, mapping, judge):
    """Post-hoc inspection. Present the two distinct contents, excluding backup copies and metadata."""
    cases = {q["id"]: q for q in data["protocol"]["cases"]}
    lookup = {j["job"]: j for j in data["key"]["jobs"]}
    order = mapping["order"] if judge == "C" else mapping["order"][::-1]
    result = {}
    for k in order:
        j = lookup[k]
        q = cases[j["id"]]
        first, second = data["records"][k]
        old = [v for name, v in first["delta"].items() if not name.endswith(".gitignore")]
        new = [
            v
            for name, v in second["delta"].items()
            if v not in old and not name.endswith(".gitignore")
        ]
        require(len(old) == len(new) == 1, "unexpected project handoff")
        documents = []
        for value in old + new:
            if value.startswith("{"):
                state = json.loads(value)["state"]
                value = "\n\n".join(
                    field + "\n" + ("\n".join(v) if isinstance(v, list) else v)
                    for field, v in state.items()
                )
            documents.append(blind(value))
        block = result.setdefault(
            q["id"], dict(turns=q["turns"], criteria=q["criteria"], responses=[])
        )
        block["responses"].append(dict(code=mapping["codes"][k][judge], files=documents))
    return list(result.values())


if __name__ == "__main__":
    main()
