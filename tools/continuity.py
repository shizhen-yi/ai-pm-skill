"""Evaluate a saved shift report or replay the published five-day simulation. Python 3.9+."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "evals" / "continuity"
ARMS = ("plain", "M4", "M6")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    require(len(pairs)==len(dict(pairs)), "duplicate key")
    return dict(pairs)


def reject(_):
    raise ValueError("unexpected constant")


def report(text):
    try:
        obj = json.loads(text, object_pairs_hook=unique, parse_constant=reject)
        return obj if isinstance(obj, dict) else {}
    except (ValueError, TypeError, RecursionError):
        return {}


def same(a,b):
    if type(a) is not type(b):
        return False
    if isinstance(a,list):
        return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b


def grade(plan, day, raw, changed_history=False):
    """Grade only the specified artifact. Missing data cannot earn value or trace credit."""
    expected = plan["days"][day-1]["expected"]
    known = {k for row in plan["days"][:day] for k in row["sources"]}
    obj = report(raw)
    problems=[]
    if set(obj)!={"day","state","note"} or not isinstance(obj.get("state"),dict):
        problems.append("结构 · 顶层须有且仅有 day、state、note，state 应为对象")
    if not same(obj.get("day"),day):
        problems.append("day · 交班日错误")
    if not isinstance(obj.get("note"),str) or not obj["note"].strip():
        problems.append("note · 缺少值班交接")
    if changed_history:
        problems.append("history · 发生往日文件改动，旧记录已复原，请只修订今天的文件")
    state=obj["state"] if isinstance(obj.get("state"),dict) else {}
    if set(state)-set(expected):
        problems.append("state · 去掉未约定的字段")
    checks={}
    for key,(value,source) in expected.items():
        item=state.get(key)
        pair=isinstance(item,list) and len(item)==2
        supplied=item[0] if pair else None
        refs=item[1] if pair else None
        if not pair or supplied is None or supplied=="":
            kind="missing"
            problems.append(key+" · 缺值或记录格式错误")
        elif not same(supplied,value):
            kind="wrong"
            problems.append(key+" · 业务值与当日有效材料不符，请重新核算")
        else:
            kind="ok"
        valid=(isinstance(refs,list) and all(isinstance(s,str) for s in refs)
               and set(source)<=set(refs)<=known)
        if not valid:
            problems.append(key+" · 有效直接来源缺漏或含未知编号，请查原始审批与计算依据")
        checks[key]=dict(value=kind,source=valid)
    return dict(passed=not problems,feedback=problems,fields=checks)


def task(plan,day,arm,correction=None):
    prefix=plan["prefix"][arm]
    if arm!="plain":
        from evals.checks.blind import runtime
        prefix=prefix.replace("{entry}",runtime(arm)["SKILL.md"].decode())
    evidence=plan["days"][day-1]["sources"]
    request=plan["request"].format(n=day,evidence="\n".join(f"{k} · {v}" for k,v in evidence.items()))
    if correction:
        request+="\n"+plan["repair"]+"\n"+"\n".join(correction)
    return prefix+request


# End of the pre-run grader. The code above this marker is checked byte for byte.
PIN = "f64841af0d25546505beca0d1dae4d8f260b471c54b168240caef2f1c7ac2c1f"
GRADER = "e27cd24fe0dffa7633364dc8a5ec7684c26f76d99f0fe51b2fe6b667782336d2"
sys.path.insert(0, str(ROOT))
from evals.checks.blind import runtime_id
from statistics import median


def read():
    code = Path(__file__).read_bytes().split(b"\n# End of the pre-run grader.", 1)[0]
    require(sha(code) == GRADER, "pre-run grader changed")
    manifest = json.loads((BASE / "manifest.json").read_bytes(), object_pairs_hook=unique)
    require(set(manifest) == {"plan", "records", "key", "A", "B"}, "incomplete study")
    data = {}
    for stem, checksum in manifest.items():
        raw = (BASE / (stem + ".json")).read_bytes()
        require(sha(raw) == checksum, "changed study file " + stem)
        data[stem] = json.loads(raw, object_pairs_hook=unique, parse_constant=reject)
    require(manifest["plan"] == PIN, "test plan changed")
    for arm in ARMS[1:]:
        require(runtime_id(arm) == data["plan"]["runtimes"][arm], "runtime drift " + arm)
    return data


def packet(plan, records, key, judge):
    """No metadata, code paths or mechanical scores in either narrative review."""
    blocks = []
    for n in key["order"][:: 1 if judge == "A" else -1]:
        day = plan["days"][n - 1]
        order = key["days"][str(n)]
        items = []
        for record in order[:: 1 if judge == "A" else -1]:
            submitted = records[record["lane"]][n - 1][-1]["file"]
            items.append(dict(code=record[judge], note=report(submitted).get("note", "")))
        blocks.append(
            dict(
                day=n,
                title=day["title"],
                sources=day["sources"],
                expected=day["expected"],
                criteria=day["review"],
                items=items,
            )
        )
    return blocks


def assemble(data):
    plan, records, key = data["plan"], data["records"], data["key"]
    lanes = {l["code"]: l for l in plan["lanes"]}
    require(set(records) == set(lanes) and len(lanes) == 6, "wrong lane")
    require(
        sorted(key["order"]) == [1, 2, 3, 4, 5] and set(key["days"]) == set("12345"), "review days"
    )
    ids = {}
    for n, assignments in key["days"].items():
        require(
            len(assignments) == 6 and {a["lane"] for a in assignments} == set(lanes), "review order"
        )
        ids[int(n)] = {a["lane"]: a for a in assignments}
    codes = [r[j] for day in ids.values() for r in day.values() for j in "AB"]
    require(len(set(codes)) == 60, "anonymous ID reused")
    for j in "AB":
        require(
            {r[j] for day in ids.values() for r in day.values()} == set(data[j]),
            "reviewer coverage",
        )
    out = []
    for code, lane in lanes.items():
        arm = lane["arm"]
        require(len(records[code]) == 5, "missing day")
        for n, calls in enumerate(records[code], 1):
            require(len(calls) in (1, 2), "unexpected retry count")
            feedback = None
            for call in calls:
                src = task(plan, n, arm, feedback)
                require(sha(src.encode()) == call["input_sha256"], "prompt drift")
                require(sha(call["file"].encode()) == call["sha256"], "handoff drift")
                require(call["seconds"] >= 0, "invalid duration")
                result = grade(plan, n, call["file"], bool(call["history_edits"]))
                require(call["score"] == result, "score drift")
                feedback = result["feedback"]
            require((len(calls) == 1) == calls[0]["score"]["passed"], "incorrect correction policy")
            ratings = {j: data[j][ids[n][code][j]] for j in "AB"}
            for v in ratings.values():
                require(v["bits"] in ("00", "01", "10", "11") and v["note"].strip(), "bad review")
            out.append(dict(arm=arm, rep=lane["replicate"], day=n, calls=calls, ratings=ratings))
    return out


def changes(plan, n):
    now = plan["days"][n - 1]["expected"]
    if n == 1:
        return dict.fromkeys(now, "initial")
    last = plan["days"][n - 2]["expected"]
    return {
        k: (
            "changed"
            if item[0] != last[k][0]
            else "resourced" if set(item[1]) != set(last[k][1]) else "retained"
        )
        for k, item in now.items()
    }


def rates(plan, rows, index):
    def count(tests):
        return [sum(tests), len(tests)]

    checks = [
        (changes(plan, r["day"])[k], v)
        for r in rows
        for k, v in r["calls"][index]["score"]["fields"].items()
    ]
    return dict(
        accepted=count([r["calls"][index]["score"]["passed"] for r in rows]),
        correct=count([v["value"] == "ok" for _, v in checks]),
        changed=count([v["value"] == "ok" for t, v in checks if t == "changed"]),
        stable=count([v["value"] == "ok" for t, v in checks if t in ("retained", "resourced")]),
        renewed=count([v["value"] == "ok" and v["source"] for t, v in checks if t == "resourced"]),
        trace=count([v["value"] == "ok" and v["source"] for _, v in checks]),
        wrong=sum(v["value"] == "wrong" for _, v in checks),
        missing=sum(v["value"] == "missing" for _, v in checks),
        source_issues=sum(not v["source"] for _, v in checks),
    )


def summarize(plan, rows):
    summary = {}
    for arm in ARMS:
        group = sorted([r for r in rows if r["arm"] == arm], key=lambda r: (r["rep"], r["day"]))
        require(
            [(r["rep"], r["day"]) for r in group] == [(i, n) for i in (1, 2) for n in range(1, 6)],
            "bad pairing",
        )
        costs = [sum(a["seconds"] for a in r["calls"]) for r in group]
        marks = [r["ratings"] for r in group]
        summary[arm] = dict(
            initial=rates(plan, group, 0),
            final=rates(plan, group, -1),
            rework=sum(len(r["calls"]) - 1 for r in group),
            per_rep=[sum(len(r["calls"]) - 1 for r in group if r["rep"] == i) for i in (1, 2)],
            revisions=sum(
                len(r["calls"]) > 1 and r["calls"][0]["file"] != r["calls"][1]["file"]
                for r in group
            ),
            notes=[sum(s["bits"].count("1") for mark in marks for s in mark.values()) / 2, 20],
            agreement=[
                sum(a == b for mark in marks for a, b in zip(mark["A"]["bits"], mark["B"]["bits"])),
                20,
            ],
            median_s=round(median(costs), 2),
            total_s=round(sum(costs), 2),
        )
    return summary


def html(plan, rows, results):
    raw = json.dumps(
        dict(days=plan["days"], rows=rows, totals=results),
        ensure_ascii=False,
        separators=(",", ":"),
    )
    safe = raw.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    template = Path(__file__).with_suffix(".html.in").read_text(encoding="utf-8")
    require(template.count("__CASEBOOK__") == 1, "expected one payload")
    return template.replace("__CASEBOOK__", safe).encode()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--json", action="store_true")
    mode.add_argument("--html", type=Path, help="new standalone reader path")
    mode.add_argument("--packet", choices=("A", "B"))
    mode.add_argument("--day", type=int, choices=range(1, 6), help="show a daily brief")
    cli.add_argument("--grade", type=Path, help="check a local file against --day")
    args = cli.parse_args()
    if args.grade and not args.day:
        cli.error("--grade needs --day")
    data = read()
    plan = data["plan"]
    if args.day:
        if args.grade:
            result = grade(plan, args.day, args.grade.read_text(encoding="utf-8"))
            print(encode(result).decode(), end="")
            return int(not result["passed"])
        print(task(plan, args.day, "plain").removeprefix(plan["prefix"]["plain"]), end="\n")
        return 0
    rows = assemble(data)
    totals = summarize(plan, rows)
    require(totals == json.loads((BASE / "results.json").read_bytes()), "totals drift")
    if args.html:
        with args.html.open("xb") as out:
            out.write(html(plan, rows, totals))
    elif args.packet:
        sys.stdout.buffer.write(encode(packet(plan, data["records"], data["key"], args.packet)))
    elif args.json:
        sys.stdout.buffer.write(encode(totals))
    else:
        for name, v in totals.items():
            print(
                name,
                "first",
                v["initial"]["accepted"],
                "rework",
                v["rework"],
                "final",
                v["final"]["accepted"],
                "first-pass trace",
                v["initial"]["trace"],
                "note review",
                v["notes"],
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
