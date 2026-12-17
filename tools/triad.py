"""Verify the held-out three-arm study, inspect one task or build an offline reader."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import mean, median
import argparse
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evals.checks.blind import runtime, runtime_id
from tools.paired import encode, require, width

BASE = ROOT / "evals" / "triad"
ARMS = ("plain", "M4", "M5")
BRIEF = ("plain", "M5.1")
BRIEF_HASH = {
    "protocol.json": "835939866e776457c16d16e04b496b60c4c217dafe54ff57a2deb91d3b8c0cab",
    "key.json": "b8d2cde04d8c63039f2f28a43684071faca8f1568bfb1be824d31557ae304b92",
    "M5.1": "9b87ef5ff8fe885f5229455e4e5f175396eb1cf61149b15309ceb928ad6f12c4",
}
JUDGES = ("A", "B")
FROZEN = {
    "protocol.json": "072efc0ad75d6ec41745f33c049e2a5568532ceb94b29841e98c87244405bfd7",
    "key.json": "3aef87398053da8ba2afd5cb45c3906fd4686cd34264105ce9e0f4d37745629f",
    "M4": "ca8f890a8d01ff5d2b13cbbe943ec7826e9fabf4005aa21aba64dee964a66ab0",
    "M5": "d072e22e0b4fdf6b3787e6c1d3fc112ddb3692d745cf1948503a5498270dfc02",
}


def read(name, brief=False):
    folder = BASE / "brief" if brief else BASE
    return json.loads((folder / name).read_bytes())


def prompt(plan, q, arm):
    prefix = plan["prefix"]["plain"]
    if arm != "plain":
        entry = runtime(arm)["SKILL.md"].decode()
        prefix = plan["prefix"]["guided"].replace("{entry}", entry)
    return prefix + plan["shared"] + q["prompt"]


def validate(data, brief=False):
    arms = BRIEF if brief else ARMS
    frozen = BRIEF_HASH if brief else FROZEN
    count = 6 if brief else 12
    plan, key, records = data["protocol"], data["key"], data["records"]
    for version in arms[1:]:
        require(runtime_id(version) == plan["runtime_sha256"][version] == frozen[version],
                "different runtime " + version)
    cases = {q["id"]: q for q in plan["questions"]}
    recalls = {q["id"]: q for q in plan["checks"]}
    require(list(cases) == [f"{i:02}" for i in range(1, count + 1)] and
            all(len(q["criteria"]) == 5 for q in cases.values()), "invalid tasks")
    require(set(recalls) == (set() if brief else {"14", "16", "17"}), "invalid regression set")
    jobs = key["jobs"]
    matrix = [(k, a, n) for k in cases for a in arms for n in (1, 2)]
    matrix += [(k, "M5", n) for k in recalls for n in (1, 2)]
    require(Counter((j["id"], j["arm"], j["repeat"]) for j in jobs) == Counter(matrix),
            "different assignment")
    require(len(records) == len(jobs) and set(records) == {j["job"] for j in jobs},
            "missing or duplicate answer")
    fresh = [j for j in jobs if j["id"] in cases]
    require(len(key["order"]) == len(fresh) and set(key["order"]) == {j["job"] for j in fresh},
            "unexpected blind packet")
    require(len({j[k] for j in fresh for k in ("job", *JUDGES)}) == 3 * len(fresh),
            "reused review ID")
    for judge in JUDGES:
        require(set(data[judge]) == {j[judge] for j in fresh}, "review key mismatch")
    merged = {**cases, **recalls}
    for j in jobs:
        r = records[j["job"]]
        source = prompt(plan, merged[j["id"]], j["arm"])
        require(sha256(source.encode()).hexdigest() == r["input_sha256"], "input drift")
        require(sha256(r["answer"].encode()).hexdigest() == r["answer_sha256"], "answer drift")
    return cases


def study(brief=False):
    folder = BASE / "brief" if brief else BASE
    frozen = BRIEF_HASH if brief else FROZEN
    manifest = read("manifest.json", brief)
    require(set(manifest) == {"protocol", "key", "records", *JUDGES}, "manifest fields")
    data = {}
    for stem, checksum in manifest.items():
        name = stem + ".json"
        b = (folder / name).read_bytes()
        require(sha256(b).hexdigest() == checksum == frozen.get(name, checksum), "changed " + name)
        data[stem] = json.loads(b)
    cases = validate(data, brief)
    rows, recalls = [], []
    for j in data["key"]["jobs"]:
        raw = data["records"][j["job"]]
        text = raw["answer"]
        row = dict(id=j["id"], arm=j["arm"], attempt=j["repeat"], text=text,
                   seconds=raw["attempts"][-1]["seconds"], commands=raw["commands"])
        if j["id"] not in cases:
            recalls.append(row)
            continue
        q = cases[j["id"]]
        scores = {r: data[r][j[r]] for r in JUDGES}
        for s in scores.values():
            bits = s["bits"]
            require(isinstance(bits, str) and len(bits) == 5 and set(bits) <= set("01"),
                    "expected five binary marks")
            require(s["note"].strip() and (text or "1" not in bits), "incomplete review")
        n = width(q, text)
        row.update(scores=scores, length=n, within=bool(text) and n <= q["limit"],
                   value=mean(s["bits"].count("1") for s in scores.values()))
        rows.append(row)
    return data["protocol"], rows, recalls


def summarize(plan, rows, brief=False):
    arms = BRIEF if brief else ARMS
    by_case = {}
    for q in plan["questions"]:
        subset = [r for r in rows if r["id"] == q["id"]]
        by_case[q["id"]] = {a: mean(r["value"] for r in subset if r["arm"] == a) for a in arms}
    same = sum(x == y for r in rows for x, y in zip(r["scores"]["A"]["bits"], r["scores"]["B"]["bits"]))
    result = dict(questions=by_case, answers=sum(bool(r["text"]) for r in rows),
                  agreed=same, checks=5 * len(rows), arms={}, versus={})
    for a in arms:
        selected = [r for r in rows if r["arm"] == a]
        values = [r["value"] for r in selected]
        result["arms"][a] = dict(
            points=sum(values), maximum=len(values) * 5, mean=mean(values),
            per_judge={j: sum(r["scores"][j]["bits"].count("1") for r in selected) for j in JUDGES},
            per_round=[sum(r["value"] for r in selected if r["attempt"] == n) for n in (1, 2)],
            full_marks=values.count(5), within_limit=sum(r["within"] for r in selected),
            used_shell=sum(r["commands"] > 0 for r in selected),
            median_seconds=round(median(r["seconds"] for r in selected), 2))
    for a in arms[:-1]:
        d = [q[arms[-1]] - q[a] for q in by_case.values()]
        # Sensitivity to one task. These are descriptive bounds, not a confidence interval.
        leave_one = [(sum(d) - x) / (len(d) - 1) for x in d]
        result["versus"][a] = dict(change=mean(d), wins=sum(x > 0 for x in d),
                                   ties=d.count(0), losses=sum(x < 0 for x in d),
                                   leave_one_out=[min(leave_one), max(leave_one)])
    return result


def diagnostic(plan):
    """Retests were run after viewing results. Never pass these rows to summarize()."""
    obj = read("diagnostic.json")
    version = obj["version"]
    require(version == "M5.1" and runtime_id(version) == obj["runtime_sha256"] ==
            BRIEF_HASH["M5.1"],
            "diagnostic snapshot drift")
    tasks = {q["id"]: q for q in plan["questions"] + plan["checks"]}
    output = obj["rows"]
    require(Counter((r["id"], r["attempt"]) for r in output)
            == Counter((i, n) for i in tasks for n in (1, 2)), "missing retest")
    result = []
    for row in output:
        q = tasks[row["id"]]
        text = row["answer"]
        source = prompt(plan, q, version)
        require(sha256(source.encode()).hexdigest() == row["input_sha256"], "retest input drift")
        require(sha256(text.encode()).hexdigest() == row["answer_sha256"], "retest answer drift")
        count = width(q, text)
        result.append(dict(id=q["id"], attempt=row["attempt"], text=text, length=count,
                           within=bool(text) and count <= q["limit"]))
    return result


def html(plan, rows, extra, result):
    short, answers, _ = study(brief=True)
    scores = summarize(short, answers, brief=True)
    require(scores == read("results.json", brief=True), "short task totals mismatch")
    brief = dict(tasks=short["questions"], rows=answers, totals=scores)
    obj = dict(brief=brief, tasks=plan["questions"], rows=rows, extra=extra, totals=result,
               diagnostics=diagnostic(plan), prior=plan["checks"])
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    raw = raw.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    template = Path(__file__).with_name("triad.html.in").read_text(encoding="utf-8")
    require(template.count("__TRIAD_DATA__") == 1, "expected a single data slot")
    return template.replace("__TRIAD_DATA__", raw).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=[f"{i:02}" for i in range(1, 13)] + ["14", "16", "17"])
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--prompt", choices=(*ARMS, "M5.1"), help="emit a complete input with --case")
    parser.add_argument("--diagnostic", action="store_true", help="inspect the separate M5.1 retest")
    parser.add_argument("--html", type=Path, help="write a new self-contained review page")
    parser.add_argument("--brief", action="store_true", help="separate six-task M5.1 comparison")
    args = parser.parse_args()
    arms = BRIEF if args.brief else ARMS
    if args.brief and (args.html or args.diagnostic or (args.case and int(args.case) > 6)):
        parser.error("--brief supports only its own cases 01 to 06, --json and --prompt")
    if args.prompt and args.prompt not in arms and not (not args.brief and args.prompt == "M5.1"):
        parser.error("invalid group for this comparison")
    if args.prompt and not args.brief and args.case in ("14", "16", "17") and args.prompt not in ("M5", "M5.1"):
        parser.error("only M5 and M5.1 were rerun on the earlier tasks")
    plan, rows, extra = study(args.brief)
    result = summarize(plan, rows, args.brief)
    require(result == read("results.json", args.brief), "totals mismatch")
    if args.diagnostic:
        retests = diagnostic(plan)
        if args.case:
            for row in retests:
                if row["id"] == args.case:
                    print(row["attempt"], row["length"], row["text"], sep="\\n")
        else:
            main_ids = {q["id"] for q in plan["questions"]}
            for name, base in (("main prompts", True), ("prior prompts", False)):
                part = [r for r in retests if (r["id"] in main_ids) == base]
                print("M5.1", name, "within limit", sum(r["within"] for r in part), "/", len(part))
        return
    if args.html:
        with args.html.open("xb") as f:
            f.write(html(plan, rows, extra, result))
    elif args.prompt and not args.case:
        parser.error("--prompt requires --case")
    elif args.case:
        q = next(x for x in plan["questions"] + plan["checks"] if x["id"] == args.case)
        if args.prompt:
            sys.stdout.write(prompt(plan, q, args.prompt))
            return
        print(q["prompt"], *q["criteria"], sep="\n")
        for r in rows + extra:
            if r["id"] != args.case:
                continue
            print("\n", r["arm"], r["attempt"], r.get("value", "regression only"))
            print(r["text"])
            for j, s in r.get("scores", {}).items():
                print(j, s["bits"], s["note"])
    elif args.json:
        print(encode(result).decode(), end="")
    else:
        for name, arm in result["arms"].items():
            print(name, arm["points"], "/", arm["maximum"], "within limit", arm["within_limit"], "/", len(rows) // len(arms))
        for name, d in result["versus"].items():
            print(arms[-1], "vs", name, "W/T/L", d["wins"], d["ties"], d["losses"])
        print("Agreement", result["agreed"], "/", result["checks"])


if __name__ == "__main__":
    main()
