#!/usr/bin/env python3
"""Small, offline decision calculator. Money is decimal, ratios use up to 16 significant digits."""

import argparse
import json
import re
import sys
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, localcontext

ZERO = Decimal("0")
MAX_DIGITS = 100


def dec(value, name):
    if not re.fullmatch(r"[0-9]{1,20}(?:\.[0-9]{1,12})?", str(value)):
        raise ValueError(
            name + " needs a nonnegative decimal (20 integer, 12 fractional digits max)"
        )
    return Decimal(str(value))


def ds(x):
    return format(x, "f")


def ratio(x, y):
    with localcontext() as ctx:
        ctx.prec = 16
        return ds(x / y) if y else None


def nonneg(args, names):
    out = {}
    for n in names:
        out[n] = dec(getattr(args, n), n)
        if out[n] < ZERO:
            raise ValueError(n + " must be >= 0")
    return out


def do_profit(a):
    q = nonneg(a, ("quantity", "price", "variable_cost", "fixed_cost"))
    revenue = q["price"] * q["quantity"]
    variable = q["variable_cost"] * q["quantity"]
    gross = revenue - variable
    net = gross - q["fixed_cost"]
    result = {
        "quantity": ds(q["quantity"]),
        "revenue": ds(revenue),
        "gross_profit": ds(gross),
        "net_profit": ds(net),
        "gross_margin": ratio(gross, revenue),
    }
    if (a.baseline_revenue is None) != (a.baseline_cost is None):
        raise ValueError("baseline_revenue and baseline_cost must be supplied together")
    if a.baseline_revenue is not None:
        br = dec(a.baseline_revenue, "baseline_revenue")
        bc = dec(a.baseline_cost, "baseline_cost")
        if br < ZERO or bc < ZERO:
            raise ValueError("baseline values must be >= 0")
        bnet = br - bc
        result["baseline_net"] = ds(bnet)
        result["net_change"] = ds(net - bnet)
    result["roi"] = ratio(net, variable + q["fixed_cost"])
    return result


def do_break_even(a):
    q = nonneg(a, ("fixed_cost", "price", "variable_cost", "target"))
    unit = q["price"] - q["variable_cost"]
    if q["fixed_cost"] + q["target"] == ZERO:
        return {
            "feasible": True,
            "quantity": 0,
            "unit_contribution": ds(unit),
            "at_quantity": "0",
            "previous_quantity": None,
            "previous_result": None,
        }
    if unit <= ZERO:
        return {"feasible": False, "reason": "unit_contribution_not_positive", "quantity": None}
    raw = (q["fixed_cost"] + q["target"]) / unit
    n = int(raw.to_integral_value(rounding=ROUND_CEILING))
    return {
        "feasible": True,
        "quantity": n,
        "unit_contribution": ds(unit),
        "at_quantity": ds(unit * n - q["fixed_cost"]),
        "previous_quantity": n - 1,
        "previous_result": ds(unit * (n - 1) - q["fixed_cost"]),
    }


def do_savings(a):
    q = nonneg(a, ("baseline", "fixed_cost", "per_unit", "target"))
    room = q["baseline"] - q["fixed_cost"] - q["target"]
    if q["per_unit"] == ZERO:
        return {"feasible": room >= ZERO, "max_units": None, "reason": "no_unit_cost"}
    if room < ZERO:
        return {"feasible": False, "reason": "target_unreachable", "max_units": None}
    n = int((room / q["per_unit"]).to_integral_value(rounding=ROUND_FLOOR))

    def saving(k):
        return q["baseline"] - q["fixed_cost"] - q["per_unit"] * k

    return {
        "feasible": True,
        "max_units": n,
        "next_units": n + 1,
        "savings_at_max": ds(saving(n)),
        "savings_at_next": ds(saving(n + 1)),
        "target": ds(q["target"]),
    }


def do_capacity(a):
    q = nonneg(a, ("capacity", "reserved", "load", "per_unit"))
    available = q["capacity"] - q["reserved"] - q["load"]
    if available < ZERO:
        return {
            "feasible": False,
            "reason": "reserved_and_existing_load_exceed_capacity",
            "available": ds(available),
        }
    if q["per_unit"] == ZERO:
        return {
            "feasible": True,
            "available": ds(available),
            "max_units": None,
            "next_units": None,
            "reason": "zero_load_per_unit",
        }
    max_units = int((available / q["per_unit"]).to_integral_value(rounding=ROUND_FLOOR))
    used = q["reserved"] + q["load"] + q["per_unit"] * max_units
    return {
        "feasible": True,
        "available": ds(available),
        "max_units": max_units,
        "next_units": max_units + 1,
        "load_at_max": ds(used),
        "load_at_next": ds(used + q["per_unit"]),
    }


def build_parser():
    p = argparse.ArgumentParser(
        description="Local decision calculator with JSON output. 离线精确计算收益、盈亏平衡和容量。"
    )
    s = p.add_subparsers(dest="command", required=True)
    x = s.add_parser("profit", help="gross/net profit and ROI (毛利、净收益、ROI)")
    x.add_argument("--quantity", required=True)
    x.add_argument("--price", required=True)
    x.add_argument("--variable-cost", required=True, dest="variable_cost")
    x.add_argument("--fixed-cost", required=True, dest="fixed_cost")
    x.add_argument("--baseline-revenue", dest="baseline_revenue")
    x.add_argument("--baseline-cost", dest="baseline_cost")
    x.set_defaults(fn=do_profit)
    x = s.add_parser(
        "break-even",
        aliases=["breakeven"],
        help="minimum integer quantity; shows adjacent quantity (整数盈亏平衡)",
    )
    x.add_argument("--fixed-cost", required=True, dest="fixed_cost")
    x.add_argument("--price", required=True)
    x.add_argument("--variable-cost", required=True, dest="variable_cost")
    x.add_argument("--target", default="0", help="extra savings/profit target")
    x.set_defaults(fn=do_break_even)
    x = s.add_parser(
        "savings", help="maximum integer units meeting savings target (节省目标最多量)"
    )
    x.add_argument("--baseline", required=True)
    x.add_argument("--fixed-cost", required=True, dest="fixed_cost")
    x.add_argument("--per-unit", required=True, dest="per_unit")
    x.add_argument("--target", required=True)
    x.set_defaults(fn=do_savings)
    x = s.add_parser("capacity", help="maximum units after reservation and current load (容量)")
    x.add_argument("--capacity", required=True)
    x.add_argument("--reserved", default="0")
    x.add_argument("--load", default="0")
    x.add_argument("--per-unit", required=True, dest="per_unit")
    x.set_defaults(fn=do_capacity)
    return p


def main(argv=None):
    try:
        a = build_parser().parse_args(argv)
        with localcontext() as ctx:
            ctx.prec = MAX_DIGITS
            print(json.dumps(a.fn(a), ensure_ascii=False, separators=(",", ":")))
        return 0
    except ValueError as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False, separators=(",", ":")))
        return 2


if __name__ == "__main__":
    sys.exit(main())
