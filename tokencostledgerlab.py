"""Reconcile model usage from explicit prices without API calls."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "TokenCostLedgerLab"
TAGLINE = "Reconcile model usage from explicit prices without API calls."


def analyze(data, base_dir):
    """Use isolated decimal arithmetic. Refuse a rounded result at a budget boundary."""
    from decimal import Context, DecimalException, Inexact, localcontext

    try:
        with localcontext(Context(prec=100)) as ctx:
            ctx.traps[Inexact] = True
            return _ledger(data)
    except DecimalException as exc:
        raise ValueError("cost calculation exceeds exact decimal range") from exc


def _ledger(data):
    from decimal import Decimal, InvalidOperation

    def dec(x):
        try:
            d = Decimal(str(x))
        except InvalidOperation:
            raise ValueError("invalid decimal") from None
        if not d.is_finite() or d < 0:
            raise ValueError("invalid cost")
        return d

    rates = data["rates"]
    rr = rows(data, "records")
    if not isinstance(rates, dict):
        raise ValueError("rates must be mapping")
    limits = {}
    if "model_budgets_usd" in data:
        declared = data["model_budgets_usd"]
        if (
            not isinstance(declared, dict)
            or not declared
            or any(not isinstance(k, str) or not k.strip() for k in declared)
        ):
            raise ValueError("model_budgets_usd requires named models")
        limits = {key: dec(amount) for key, amount in declared.items()}
    total = Decimal(0)
    per = {}
    unknown = set()
    tokens = 0
    for r in rr:
        m = r["model"]
        i = integer(r["input_tokens"], 0, 10**12)
        c = integer(r["cached_tokens"], 0, i)
        o = integer(r["output_tokens"], 0, 10**12)
        if not isinstance(m, str) or not m:
            raise ValueError("invalid model")
        tokens += i + o
        if m not in rates:
            unknown.add(m)
            continue
        p = rates[m]
        cost = ((i - c) * dec(p["input"]) + c * dec(p["cached"]) + o * dec(p["output"])) / Decimal(
            1000000
        )
        total += cost
        per[m] = per.get(m, Decimal(0)) + cost
    budget = dec(data["budget_usd"]) if "budget_usd" in data else None
    result = report(
        not unknown and (budget is None or total <= budget),
        {
            "requests": len(rr),
            "tokens": tokens,
            "known_cost_usd": str(total),
            "unknown_models": len(unknown),
        },
        {
            "model_costs_usd": {m: str(v) for m, v in sorted(per.items())},
            "missing_rates": sorted(unknown),
            "budget_exceeded": budget is not None and total > budget,
        },
    )
    if limits:
        budgets = []
        exceeded = 0
        for model, limit in sorted(limits.items()):
            spent = per.get(model, Decimal(0))
            available = limit - spent if model not in unknown else None
            over = available < 0 if available is not None else None
            exceeded += over is True
            budgets.append(
                {
                    "model": model,
                    "budget_usd": str(limit),
                    "remaining_usd": str(available) if available is not None else None,
                    "exceeded": over,
                }
            )
        result["details"]["model_budgets"] = budgets
        result["summary"]["over_budget_models"] = exceeded
        result["ok"] = result["ok"] and not exceeded
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
