// Inlined in the single-file workflow reader. Money stays in integer cents.
function reviewBudget(costs, count) {
  const invalid = costs.findIndex((s) => !/^\d{1,10}(?:\.\d{1,2})?$/.test(s));
  if (invalid >= 0) return { error: "v" + invalid };
  if (!/^\d{1,20}$/.test(count)) return { error: "reviews" };

  const [old, fixed, unit, target] = costs.map((s) => {
    const [whole, part = ""] = s.split(".");
    return BigInt(whole) * 100n + BigInt(part.padEnd(2, "0"));
  });
  const reviews = BigInt(count);
  const room = old - fixed - target;
  const saving = old - fixed - reviews * unit;
  const limit = room < 0n || unit === 0n ? null : room / unit;
  const atLimit = limit === null ? null : old - fixed - limit * unit;
  return {
    costs, reviews, target, saving, margin: saving - target, feasible: room >= 0n,
    room, limit, atLimit, next: limit === null ? null : atLimit - unit,
  };
}

// Use only the fictional texts from examples/review-input.json. Avoid converting
// a large integer count through Number, which would round it before download.
function reviewInput(budget) {
  const [baseline, fixed_cost, per_unit, target] = budget.costs;
  const text = JSON.stringify({
    baseline, fixed_cost, per_unit, target,
    prd: "REQ-1 audience: staff editors\nREQ-1 deadline: 2 min",
    acceptance: "REQ-1 audience: staff editors\nREQ-1 deadline: 120 s",
    release: "REQ-1 audience: all registered authors\nREQ-1 deadline: 150 s",
  }, null, 2);
  return text.slice(0, -2) + ',\n  "reviews": ' + budget.reviews.toString() + '\n}\n';
}
