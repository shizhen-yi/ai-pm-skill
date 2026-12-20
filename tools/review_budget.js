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

// Both the newsroom exercise and the budget reader export this flat schema.
// Do not coerce the count to Number. A saved count may be 20 digits long.
const REVIEW_LIMIT_BYTES = 8192;
const REVIEW_MONEY = ["baseline", "fixed_cost", "per_unit", "target"];
const REVIEW_PRD = "REQ-1 audience: staff editors\nREQ-1 deadline: 2 min";
const REVIEW_ACCEPTANCE = "REQ-1 audience: staff editors\nREQ-1 deadline: 120 s";
const REVIEW_AUDIENCE = { all: "all registered authors", staff: "staff editors" };

function releaseText(audience, seconds) {
  return "REQ-1 audience: " + REVIEW_AUDIENCE[audience] + "\nREQ-1 deadline: " + seconds + " s";
}

function reviewInput(budget, audience = "all", seconds = "150") {
  const [baseline, fixed_cost, per_unit, target] = budget.costs;
  const text = JSON.stringify({
    baseline, fixed_cost, per_unit, target,
    prd: REVIEW_PRD, acceptance: REVIEW_ACCEPTANCE, release: releaseText(audience, seconds),
  }, null, 2);
  return text.slice(0, -2) + ',\n  "reviews": ' + budget.reviews.toString() + '\n}\n';
}

// Parse only flat pairs. JSON.parse on the whole object would silently round
// large integers and discard duplicated fields. Decode strings with JSON.parse
// so escaped keys, including duplicates, have their actual JSON meaning.
function openReview(text) {
  if (text.length > REVIEW_LIMIT_BYTES) return null;
  const source = text.replace(/^\uFEFF/, "");
  const pair = /[ \t\r\n]*("(?:[^"\\]|\\.)*")[ \t\r\n]*:[ \t\r\n]*("(?:[^"\\]|\\.)*"|0|[1-9][0-9]{0,19})[ \t\r\n]*([,}])/y;
  const start = /^[ \t\r\n]*\{/.exec(source);
  if (!start) return null;
  const fields = new Map();
  pair.lastIndex = start[0].length;
  try {
    for (let i = 0; i < 8; i++) {
      const match = pair.exec(source);
      if (!match || match[3] !== (i === 7 ? "}" : ",")) return null;
      const key = JSON.parse(match[1]);
      const literal = match[2];
      const isCount = key === "reviews";
      const quoted = literal.startsWith('"');
      if (fields.has(key) || (isCount ? quoted : !quoted)) return null;
      fields.set(key, isCount ? literal : JSON.parse(literal));
    }
  } catch {
    return null;
  }
  if (/[^ \t\r\n]/.test(source.slice(pair.lastIndex))) return null;
  if (fields.get("prd") !== REVIEW_PRD || fields.get("acceptance") !== REVIEW_ACCEPTANCE) return null;
  const costs = REVIEW_MONEY.map((name) => fields.get(name));
  const count = fields.get("reviews");
  if (reviewBudget(costs, count).error) return null;
  for (const audience of Object.keys(REVIEW_AUDIENCE)) {
    for (const seconds of ["120", "150"]) {
      if (fields.get("release") === releaseText(audience, seconds)) {
        return { costs, count, audience, seconds };
      }
    }
  }
  return null;
}
