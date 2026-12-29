"""Collect the figures of Trenčín: statements from the register, budgets from official.json.

The city has no budget portal. Its yearly budgets are typed in from the closing accounts and the
debt is checked against the balance sheets.
"""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from common import register  # noqa: E402
from common.checks import Rejected, close  # noqa: E402
from common.official import build_budget  # noqa: E402

FOLDER = Path(__file__).resolve().parent
ICO, RUZ_ID = "00312037", 25694

# Both companies of the consolidated statement and the budgetary organisations that are not schools
# with their own registration number. The city has no contributory organisations.
ENTITIES = [
    {"ico": "36302724", "ruz_id": 391953, "name": "Trenčianske vodárne a kanalizácie, a. s.", "role": "voda a kanalizácia (38,8 % mesto)", "kind": "company"},
    {"ico": "37920413", "ruz_id": 78288, "name": "Mestské hospodárstvo a správa lesov", "role": "cesty, zeleň, športoviská a lesy (rozpočtová org.)", "kind": "org"},
    {"ico": "36124702", "ruz_id": 237032, "name": "Sociálne služby mesta Trenčín", "role": "starostlivosť o seniorov a jasle (rozpočtová org.)", "kind": "org"},
    {"ico": "36129755", "ruz_id": 231535, "name": "Školské zariadenia mesta Trenčín", "role": "materské školy a jedálne (rozpočtová org.)", "kind": "org"},
    {"ico": "44510152", "ruz_id": 766672, "name": "Trenčianska parkovacia spoločnosť, a. s.", "role": "parkovanie (100 % mesto)", "kind": "company"},
]


def check_official(official: dict, indiv: list[dict]) -> None:
    """The figures typed in by hand must agree with the register and with the printed totals."""
    by_year = {r["year"]: r for r in indiv}
    budget = {r["year"]: r for r in official["budget_years"]["rows"]}
    debt = official["statutory_debt"]
    base = {2013: debt["current_revenues_2013"], **{year: r["current_revenues"] for year, r in budget.items()}}
    for year, row in budget.items():
        for side in ("revenues", "expenses"):
            close(f"official.json: {side} {year}", row[f"current_{side}"] + row[f"capital_{side}"], row[f"{side}_total"], 1)
    if [r["year"] for r in debt["rows"]] != sorted(by_year):
        raise Rejected("official.json: the debt does not cover the same years as the statements")
    for row in debt["rows"]:
        year = row["year"]
        loans = by_year[year]["bank_loans"] + by_year[year]["state_loans"] + row["other_loans"]
        close(f"official.json: debt {year} and the balance sheet", row["debt"], loans, 1)
        # The city rounded the ratio of 2021 to one decimal place
        close(f"official.json: debt ratio {year}", row["debt_pct"], row["debt"] / base[year - 1] * 100, 0.05)
    account, now = official["account"], official["budget"]
    if account["year"] != max(by_year):
        raise Rejected("official.json: account is not from the last year")
    # The city does not count the loans of the Environmental Fund and the housing fund in its debt by law
    before, last = (r["debt"] for r in debt["rows"][-2:])
    borrowed = account["loans_received"] - account["environmental_fund_loan"]
    paid = account["principal_paid"] - account["housing_fund_paid"]
    close(f"official.json: loans and repayments {account['year']}", before + borrowed - paid, last, 2)
    # The debt in the half-year report is printed in millions with two decimal places
    paid = now["principal_paid"] - now["housing_fund_paid"]
    close(f"official.json: loans and repayments {now['year']}", last + now["loans_received"] - paid, now["debt"], 5000)
    fund = account["reserve_fund_start"] + account["reserve_fund_added"] - account["reserve_fund_used"]
    close(f"official.json: reserve fund {account['year']}", fund, account["reserve_fund_end"], 1)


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
            "current": r["current_revenues"] - r["current_expenses"],
            "capital": r["capital_revenues"] - r["capital_expenses"],
            "result": r["revenues_total"] - r["expenses_total"],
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
            "results": results,
            "fines": {r["year"]: r["fines"] for r in history},
            "budget": build_budget(official),
            "entities": register.entity_rows(ENTITIES, args.stored),
        },
    )


if __name__ == "__main__":
    main()
