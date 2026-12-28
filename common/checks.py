"""Checks that every city must pass before its finance.json is written."""


class Rejected(Exception):
    """The downloaded or stored source data failed validation."""


def close(label: str, one: float, other: float, tolerance: float = 0.05) -> None:
    if abs(one - other) > tolerance:
        raise Rejected(f"{label} does not add up ({one:,.2f} and {other:,.2f})")


def check_statements(rows: list[dict]) -> None:
    for r in rows:
        year = r["year"]
        close(f"bank loans {year}", r["long_term_loans"] + r["short_term_loans"], r["bank_loans"])
        revenues = ("tax_revenues", "fee_revenues", "transfers_rev", "other_rev", "provisions_rev")
        close(f"revenues {year}", sum(r[k] for k in revenues), r["revenues"])
        expenses = ("transfers_exp", "personnel", "services", "asset_depreciation", "provisions_exp", "materials", "other_exp")
        close(f"expenses {year}", sum(r[k] for k in expenses), r["expenses"])


def check_budget(budget: dict) -> None:
    for key in ("approved", "amended", "executed"):
        for side in ("revenues", "expenses"):
            parts = sum(budget[side][kind][key] for kind in ("current", "capital", "financial"))
            close(f"budget {budget['year']}, {side} ({key})", parts, budget[side]["total"][key])
        # Some cities round the programs to euros
        spent = budget["expenses"]["current"][key] + budget["expenses"]["capital"][key]
        close(f"budget {budget['year']}, programs ({key})", sum(p[key] for p in budget["programs"]), spent, 10)


def check_finance(finance: dict) -> None:
    """What build.py needs from every city. The rest of the page is left out when its data is missing."""
    years = [r["year"] for r in finance["individual"]]
    if years != list(range(years[0], years[-1] + 1)):
        raise Rejected(f"a year is missing among the statements: {years}")
    if years != [r["year"] for r in finance["consolidated"]]:
        raise Rejected("consolidated statements do not cover the same years")
    check_statements(finance["individual"])
    if any(r["residents"] is None for r in finance["individual"]):
        raise Rejected("residents are missing for some year")
    if finance["limits"][-1]["year"] != years[-1]:
        raise Rejected("the statutory debt ratio of the last year is missing")
    missing = set(years) - {r["year"] for r in finance["history"]}
    if missing:
        raise Rejected(f"the yearly budgets are missing for {sorted(missing)}")
    if finance.get("budget"):
        check_budget(finance["budget"])
