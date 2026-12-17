"""Recompute the paired review from sealed final answers and two independent score files."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import statistics as stats

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "evals" / "paired"
ARMS = ("plain", "skill")
JUDGES = ("A", "B")
LOCKED = {
    "protocol.json": "cb0b93525cb5ab0ff9fed0024b00f20a565f84afa038dc72af44fe9f81d6e06f",
    "key.json": "15a516401b98a464a2e8f68f1a96ff5447305ba475676a6bd4b5efd9273a3d2a",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode()


def load(name):
    return json.loads((BASE / name).read_bytes())


def width(q, text):
    return len(text.split()) if q["unit"] == "words" else len("".join(text.split()))


EXTRA = {
    "protocol.json": "5deacdfc02efc924ddd7dd9a6ad616a01f5cb7cfe46165f7c73c1e5a1e1e7e6b",
    "key.json": "6543335f3e736520a8cafc6efee02d3f776eecd6098381a01b97b7856e95b6ee",
}


def read_data(extra=False):
    base = BASE / "followup" if extra else BASE
    frozen = EXTRA if extra else LOCKED
    size = 6 if extra else 12

    def load(name):
        return json.loads((base / name).read_bytes())

    lock = load("manifest.json")
    require(set(lock) == {*frozen, "records.json", "A.json", "B.json"}, "invalid manifest")
    for name, expected in lock.items():
        checksum = sha256((base / name).read_bytes()).hexdigest()
        require(checksum == expected == frozen.get(name, checksum), "changed " + name)
    plan = load("protocol.json")
    key = load("key.json")
    answers = load("records.json")
    marks = {r: load(r + ".json") for r in JUDGES}
    cases = {q["id"]: q for q in plan["questions"]}
    require(len(cases) == size and all(len(q["criteria"]) == 4 for q in cases.values()), "invalid cases")
    jobs = key["jobs"]
    require(Counter((j["id"], j["arm"], j["repeat"]) for j in jobs)
            == Counter((i, arm, n) for i in cases for arm in ARMS for n in (1, 2)), "unpaired jobs")
    require(len(answers) == len(key["order"]) == 4 * size
            and set(answers) == set(key["order"]) == {j["job"] for j in jobs}, "missing answer")
    for judge in JUDGES:
        require(len(marks[judge]) == 4 * size and set(marks[judge]) == {j[judge] for j in jobs},
                "wrong review keys")
    rows = []
    for j in jobs:
        raw = answers[j["job"]]
        text = raw["answer"]
        require(sha256(text.encode()).hexdigest() == raw["answer_sha256"], "answer hash")
        q = cases[j["id"]]
        scores = {r: marks[r][j[r]] for r in JUDGES}
        for score in scores.values():
            bits = score["bits"]
            require(isinstance(bits, str) and len(bits) == 4 and set(bits) <= {"0", "1"},
                    "expected four binary marks")
            require(bool(score["note"].strip()), "missing rationale")
            if not text:
                require(bits == "0000", "credit for missing response")
        count = width(q, text)
        rows.append(dict(case=j["id"], arm=j["arm"], repeat=j["repeat"], code=j["job"],
                         text=text, scores=scores, length=count, within=bool(text) and count <= q["limit"],
                         seconds=raw["attempts"][-1]["seconds"], usage=raw["usage"],
                         value=stats.mean(s["bits"].count("1") for s in scores.values())))
    return plan, rows


def summarize(plan, rows):
    def average(sub):
        return {arm: stats.mean(r["value"] for r in sub if r["arm"] == arm) for arm in ARMS}

    questions = {}
    for q in plan["questions"]:
        sub = [r for r in rows if r["case"] == q["id"]]
        scores = average(sub)
        scores["delta"] = scores["skill"] - scores["plain"]
        questions[q["id"]] = scores
    changes = [q["delta"] for q in questions.values()]
    same = sum(a == b for r in rows for a, b in zip(r["scores"]["A"]["bits"], r["scores"]["B"]["bits"]))
    summary = dict(questions=questions, answered=sum(bool(r["text"]) for r in rows),
                   gain=stats.mean(changes), wins=sum(x > 0 for x in changes),
                   ties=changes.count(0), losses=sum(x < 0 for x in changes),
                   agreed=same, total_marks=len(rows) * 4, arms={})
    for arm in ARMS:
        sub = [r for r in rows if r["arm"] == arm]
        values = [r["value"] for r in sub]
        # The two repeats share their question and must not be counted as independent cases.
        summary["arms"][arm] = dict(
            points=sum(values), maximum=len(values)*4, mean=stats.mean(values),
            per_judge={j: sum(r["scores"][j]["bits"].count("1") for r in sub) for j in JUDGES},
            per_round=[sum(r["value"] for r in sub if r["repeat"] == i) for i in (1, 2)],
            both_judges_full_marks=values.count(4), within_limit=sum(r["within"] for r in sub),
            median_seconds=round(stats.median(r["seconds"] for r in sub if r["text"]), 2),
            median_zh=stats.median(r["length"] for r in sub
                                   if next(q for q in plan["questions"] if q["id"] == r["case"])["unit"] == "characters"),
            median_en=stats.median(r["length"] for r in sub
                                   if next(q for q in plan["questions"] if q["id"] == r["case"])["unit"] == "words"))
    return summary


def report(extra=False):
    plan, rows = read_data(extra)
    return summarize(plan, rows)


TITLES = ["Offline stocktake", "Coupons at checkout", "Price displays", "Library saves",
          "Live exhibition", "Custom albums", "Photo contest", "Seat reservations",
          "Dialect editing", "Partner preview", "Two denominators", "Local draft",
          "Packaging OCR", "Midnight retry", "Paid deposit", "Store dashboard",
          "Cost per inquiry", "Museum labels"]


def html():
    runs = []
    for extra in (False, True):
        plan, rows = read_data(extra)
        for q in plan["questions"]:
            q["en"] = TITLES[int(q["id"])-1]
        stats = summarize(plan, rows)
        require(stats == load("followup/results.json" if extra else "results.json"), "different totals")
        runs.append(dict(questions=plan["questions"], rows=rows, stats=stats))
    raw = json.dumps(runs, ensure_ascii=False, separators=(",", ":"))
    raw = raw.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    template = Path(__file__).with_name("paired.html.in").read_text(encoding="utf-8")
    require(template.count("__BLIND_DATA__") == 1, "missing data slot")
    return template.replace("__BLIND_DATA__", raw).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=[f"{n:02}" for n in range(1, 19)])
    parser.add_argument("--followup", action="store_true", help="analyze the separate six-case probe")
    parser.add_argument("--html", type=Path, help="build a new offline comparison file")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    extra = int(args.case) > 12 if args.case else args.followup
    plan, rows = read_data(extra)
    result = summarize(plan, rows)
    require(result == load("followup/results.json" if extra else "results.json"), "published totals differ")
    if args.html:
        with args.html.open("xb") as stream:
            stream.write(html())
    elif args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif args.case:
        q = next(x for x in plan["questions"] if x["id"] == args.case)
        print(q["prompt"])
        for n, c in enumerate(q["criteria"], 1):
            print(f"{n}. {c}")
        for r in rows:
            if r["case"] == args.case:
                print("\n", r["arm"], r["repeat"], r["value"], "/ 4\n", r["text"])
                for judge, s in r["scores"].items():
                    print(judge, s["bits"], s["note"])
    else:
        for arm, x in result["arms"].items():
            print(arm, x["points"], "/", x["maximum"], "within limit", x["within_limit"], "/", len(rows)//2)
        print("M4 question wins / ties / losses:", result["wins"], result["ties"], result["losses"])
        print("Reviewer agreement:", result["agreed"], "/", result["total_marks"])


if __name__ == "__main__":
    main()
