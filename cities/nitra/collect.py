"""Collect the figures of Nitra: statements from the register, budgets from official.json.

The city has no budget portal. Its yearly budgets are typed in from PDF documents and the
debt is checked against the balance sheets.
"""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from common import register  # noqa: E402
from common.checks import Rejected  # noqa: E402
from common.official import build_budget  # noqa: E402

FOLDER = Path(__file__).resolve().parent
ICO, RUZ_ID = "00308307", 27830

# The four companies that the city controls and the only contributory organisation that is active.
# Kreatívne centrum Nitra has no money, property or bank account. The budgetary organisations are
# 24 schools and school facilities. The city has 9.54 % of the water company.
ENTITIES = [
    {"ico": "36550604", "ruz_id": 619491, "name": "Nitrianska teplárenská spoločnosť, a. s.", "role": "teplo a teplá voda (51 % mesto)", "kind": "company"},
    {"ico": "31436200", "ruz_id": 180493, "name": "Nitrianske komunálne služby, s. r. o.", "role": "odvoz odpadu (100 % mesto)", "kind": "company"},
    {"ico": "31447929", "ruz_id": 158082, "name": "Službyt Nitra, s. r. o.", "role": "správa bytov a budov (100 % mesto)", "kind": "company"},
    {"ico": "36567761", "ruz_id": 94258, "name": "Nitrianska investičná, s. r. o.", "role": "nehnuteľnosti a stavby (100 % mesto)", "kind": "company"},
    {"ico": "37966456", "ruz_id": 72974, "name": "Správa zariadení sociálnych služieb", "role": "sociálne služby (príspevková org.)", "kind": "org"},
]


def check_official(official: dict, indiv: list[dict]) -> None:
    """The figures typed in by hand must agree with the register."""
    by_year = {r["year"]: r for r in indiv}
    revenues = {r["year"]: r["current_revenues"] for r in official["budget_years"]["rows"]}
    statutory = official["statutory_debt"]
    revenues[2013] = statutory["current_revenues_2013"]
    debts = {}
    for row in statutory["rows"]:
        year = row["year"]
        debts[year] = row["debt"]
        loans = by_year[year]["bank_loans"] + by_year[year]["state_loans"] + row["other_loans"]
        if abs(loans - row["debt"]) > 1:
            raise Rejected(f"official.json: debt {year} does not agree with the balance sheet ({loans - row['debt']:,.0f})")
        if abs(row["debt"] / revenues[year - 1] * 100 - row["debt_pct"]) > 0.0051:
            raise Rejected(f"official.json: debt ratio {year} does not agree with the current revenues of {year - 1}")
    account, budget = official["account"], official["budget"]
    last = account["year"]
    if last != max(by_year) or budget["year"] != last + 1:
        raise Rejected("official.json: account is not from the last year")
    for year, before, moves, after in (
        (last, debts[last - 1], account, debts[last]),
        (last + 1, debts[last], budget, budget["debt"]),
    ):
        if abs(before + moves["loans_received"] - moves["principal_paid_banks"] - after) > 1:
            raise Rejected(f"official.json: loans and repayments of {year} do not explain the change of the debt")
    if abs(budget["debt"] / revenues[last] * 100 - budget["debt_pct"]) > 0.0051:
        raise Rejected(f"official.json: debt ratio {budget['year']} does not agree with the current revenues of {last}")


def main() -> None:
    args = register.arguments(__doc__)
    official = json.loads((FOLDER / "official.json").read_text(encoding="utf-8"))
    history = official["budget_years"]["rows"]
    indiv, kons = register.city_statements(RUZ_ID, ICO, args.stored)
    check_official(official, indiv)
    register.add_debt(
        indiv,
        {r["year"]: r["debt"] for r in official["statutory_debt"]["rows"]},
        {r["year"]: r["residents"] for r in history},
    )
    results = [
        {
            "year": r["year"],
            "current": round(r["current_revenues"] - r["current_expenses"], 2),
            "capital": round(r["capital_revenues"] - r["capital_expenses"], 2),
        }
        for r in history
    ]
    register.write_finance(
        FOLDER,
        {
            "individual": indiv,
            "consolidated": kons,
            "limits": [{"year": r["year"], "debt_pct": r["debt_pct"]} for r in official["statutory_debt"]["rows"]],
            "history": history,
            "results": [{**r, "result": round(r["current"] + r["capital"], 2)} for r in results],
            "fines": {r["year"]: r["fines"] for r in history},
            "budget": build_budget(official),
            "entities": register.entity_rows(ENTITIES, args.stored),
        },
    )


if __name__ == "__main__":
    main()
