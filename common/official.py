"""Budgets typed in from PDF documents, for cities without a budget portal."""

from common.checks import Rejected


def build_budget(official: dict) -> dict:
    """The budget of the current year, checked against its own totals."""
    b = official["budget"]
    keys = ("approved", "amended", "executed")

    def total(parts: list[dict]) -> dict:
        row = {key: round(sum(p[key] for p in parts), 2) for key in keys}
        return with_pct(row)

    def with_pct(row: dict) -> dict:
        return {**row, "pct": round(row["executed"] / row["amended"] * 100, 1) if row["amended"] else 0.0}

    def check(label: str, one: float, other: float, tolerance: float = 1.0) -> None:
        if abs(one - other) > tolerance:
            raise Rejected(f"official.json: budget {b['year']}, {label} does not add up ({one:,.2f} and {other:,.2f})")

    result = {"year": b["year"], "until": b["until"], "loans_received": b["loans_received"], "principal_paid": b["principal_paid"]}
    for side in ("revenues", "expenses"):
        parts = {kind: with_pct(row) for kind, row in b[side].items()}
        result[side] = {**parts, "total": total(list(parts.values()))}
        for key in keys:
            check(f"{side} {key}", result[side]["total"][key], b["totals"][side][key])
    for kind in ("current", "capital"):
        for key in keys:
            # The reports round the programs to euros
            check(f"programs {kind} {key}", sum(p[kind][key] for p in b["programs"]), b["expenses"][kind][key], 5)
    result["programs"] = sorted(
        (
            {
                "code": p["code"],
                "name": p["name"],
                **total([p["current"], p["capital"]]),
                "capital": with_pct(p["capital"]),
            }
            for p in b["programs"]
        ),
        key=lambda p: -p["executed"],
    )
    result["capital_items"] = sorted(
        ({"name": p["name"], **p["capital"]} for p in result["programs"]), key=lambda p: -p["executed"]
    )
    return result
