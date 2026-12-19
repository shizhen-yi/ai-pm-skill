"""Review the savings target and compare three sets of declared requirements offline."""

import argparse
import json
import re
import runpy
import sys
import unicodedata
from decimal import Decimal, localcontext
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples" / "review-input.json"
MONEY = ("baseline", "fixed_cost", "per_unit", "target")
DOCUMENTS = ("prd", "acceptance", "release")
MAX_BYTES = 1_000_000


def distinct(pairs):
    obj = {}
    for name, value in pairs:
        if name in obj:
            raise ValueError("duplicate key")
        obj[name] = value
    return obj


def volume(value):
    if not re.fullmatch(r"[0-9]{1,20}", value):
        raise ValueError("reviews")
    return int(value)


def read(path, override):
    if not path.is_file():
        raise ValueError("input")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("size")
    doc = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=distinct)
    if not isinstance(doc, dict) or set(doc) != {*MONEY, "reviews", *DOCUMENTS}:
        raise ValueError("fields")
    for key in MONEY:
        if not isinstance(doc[key], str) or not re.fullmatch(
            r"[0-9]{1,20}(?:\.[0-9]{1,12})?", doc[key]
        ):
            raise ValueError(key)
    if type(doc["reviews"]) is not int:
        raise ValueError("reviews")
    doc["reviews"] = volume(str(doc["reviews"]))
    if override is not None:
        doc["reviews"] = volume(override)
    for key in DOCUMENTS:
        text = doc[key]
        if not isinstance(text, str) or not text.strip():
            raise ValueError(key)
        if any(
            unicodedata.category(ch) in ("Cc", "Cs", "Cf") and ch not in "\r\n\t"
            for ch in text
        ):
            raise ValueError(key)
    return doc


def review(doc):
    # Load only the two checked-in scripts. Never execute anything from the input.
    calc = runpy.run_path(str(ROOT / "scripts" / "calc.py"))
    audit = runpy.run_path(str(ROOT / "scripts" / "audit.py"))
    with localcontext() as ctx:
        ctx.prec = calc["MAX_DIGITS"]
        boundary = calc["do_savings"](SimpleNamespace(**doc))
        count = doc["reviews"]
        total = Decimal(doc["fixed_cost"]) + count * Decimal(doc["per_unit"])
        savings = Decimal(doc["baseline"]) - total
        margin = savings - Decimal(doc["target"])
    rows = [audit["parse"](doc[name], name) for name in DOCUMENTS]
    checked = audit["audit"](rows)
    return {
        "status": "checks_passed" if margin >= 0 and checked["ok"] else "review",
        "reviews": count,
        "savings": format(savings, "f"),
        "target": doc["target"],
        "margin": format(margin, "f"),
        "meets_target": margin >= 0,
        "max_reviews": boundary["max_units"],
        "feasible": boundary["feasible"],
        "boundary": boundary,
        "compared_fields": checked["compared_fields"],
        "issues": checked["issues"],
    }


def summary(out, zh):
    def tr(en, cn):
        return cn if zh else en

    count = out["reviews"]
    money, target = out["savings"], out["target"]
    delta = Decimal(out["margin"]).copy_abs()
    if out["status"] == "checks_passed":
        print(tr("Declared checks passed", "已声明的检查项通过"))
    else:
        print(tr("Review required", "仍需复核"))
    if Decimal(money) < 0:
        expense = Decimal(money).copy_abs()
        print(
            tr(
                f"{count} reviews cost {expense} more than the baseline. Target savings: {target}.",
                f"复核 {count} 件时比原方案多花 {expense}，目标是节省 {target}。",
            )
        )
    else:
        print(
            tr(
                f"Savings for {count} reviews: {money}. Target: {target}.",
                f"复核 {count} 件可节省 {money}，目标为 {target}。",
            )
        )
    if not out["meets_target"]:
        print(tr(f"Shortfall: {delta}", f"还差 {delta}"))
    elif delta:
        print(tr(f"Above target by {delta}", f"高出目标 {delta}"))
    else:
        print(tr("Exactly on target", "刚好达标"))
    limit = out["max_reviews"]
    if not out["feasible"]:
        print(tr("Even zero reviews miss the target.", "即使复核量为零也无法达标。"))
    elif limit is None:
        print(
            tr(
                "No review limit at zero marginal cost.",
                "单件成本为零，复核量不影响节省额。",
            )
        )
    else:
        print(
            tr(
                f"Maximum reviews at this target: {limit}",
                f"达到目标最多可复核 {limit} 件。",
            )
        )

    labels = {
        "contradiction": "数值或口径不一致",
        "document_set_incomplete": "文档不全",
        "unstructured_input": "缺少结构化记录",
        "malformed_or_duplicate": "格式错误或重复字段",
        "missing_requirement": "缺少需求",
        "missing_property": "缺少字段",
        "orphan_id": "新增需求",
        "extra_property": "新增字段",
    }
    n = len(out["issues"])
    print(
        tr(
            f"\nItems to review across the three documents: {n}",
            f"\n三稿有 {n} 处需要复核。",
        )
    )
    for item in out["issues"]:
        kind = item["kind"]
        label = labels.get(kind, kind) if zh else kind.replace("_", " ")
        info = " ".join(item.get(k) or "" for k in ("id", "property", "document"))
        print(f"- {label}  {info.strip()}".rstrip())
        for row in item.get("values", [item]):
            if "evidence" in row:
                value = row.get("value", row.get("text", ""))
                print(f"    {row['evidence']}  {value}")
    print(
        tr(
            "\nLocal calculation and field comparison only. A person decides whether to release.",
            "\n此处只计算节省额、比对已列字段。是否上线需由人判断。",
        )
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--lang", choices=("en", "zh"), default="en", help="summary language"
    )
    parser.add_argument(
        "--reviews", help="override the nonnegative integer review count"
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=SAMPLE,
        help="local JSON following examples/review-input.json",
    )
    parser.add_argument(
        "--json", action="store_true", help="emit exact decimal strings and source rows"
    )
    args = parser.parse_args()
    try:
        result = review(read(args.input, args.reviews))
    except (ValueError, OSError, RecursionError):
        message = (
            "请核对 JSON 文件、非负金额字符串和整数复核量。格式见 examples/review-input.json。"
            if args.lang == "zh"
            else "Check your JSON file, nonnegative decimal strings and integer review count. See examples/review-input.json."
        )
        print(
            json.dumps({"error": message}, ensure_ascii=False)
            if args.json
            else message,
            file=sys.stderr,
        )
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        summary(result, args.lang == "zh")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
