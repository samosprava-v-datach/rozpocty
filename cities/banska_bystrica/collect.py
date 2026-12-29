"""Collect the figures of Banská Bystrica: statements from the register, budgets from official.json.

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
ICO, RUZ_ID = "00313271", 28450

# Companies where the city has at least 20 % and the only active contributory organisation.
# BB - Biopower (40 %) has no statement for 2025 in the register. Investorský útvar mesta has no activity.
# The budgetary organisations are 13 schools.
ENTITIES = [
    {"ico": "36039225", "ruz_id": 472564, "name": "MBB, a. s.", "role": "krytá plaváreň, priemyselný park (100 % mesto)", "kind": "company"},
    {"ico": "31642365", "ruz_id": 160470, "name": "Mestské lesy Banská Bystrica, s. r. o.", "role": "lesné hospodárstvo (100 % mesto)", "kind": "company"},
    {"ico": "55023410", "ruz_id": 2123961, "name": "Dom kultúry BB, s. r. o.", "role": "dom kultúry na Námestí slobody (50 % mesto)", "kind": "company"},
    {"ico": "36016411", "ruz_id": 372799, "name": "Dopravný podnik mesta Banská Bystrica, a. s.", "role": "mestská hromadná doprava (48,98 % mesto)", "kind": "company"},
    {"ico": "36024473", "ruz_id": 385108, "name": "STEFE Banská Bystrica, a. s.", "role": "dodávka tepla (34 % mesto)", "kind": "company"},
    {"ico": "00183075", "ruz_id": 31090, "name": "Záhradnícke a rekreačné služby mesta (ZAaRES)", "role": "zeleň a športoviská (príspevková org.)", "kind": "org"},
]

# The city counted these ratios from higher current revenues than it shows for the year before
OTHER_BASE = {2017, 2018}


def check_official(official: dict, indiv: list[dict]) -> None:
    """The figures typed in by hand must agree with the register and with each other."""
    by_year = {r["year"]: r for r in indiv}
    budget = {r["year"]: r for r in official["budget_years"]["rows"]}
    for row in official["statutory_debt"]["rows"]:
        year = row["year"]
        loans = row["principal"] + by_year[year]["state_loans"] + row["other_loans"]
        if abs(loans - row["debt"]) > 2:
            raise Rejected(f"official.json: debt {year} does not agree with the loans ({loans - row['debt']:,.2f})")
        # The balance sheet adds interest that is not paid yet, 1,754 euros in 2025
        interest = by_year[year]["bank_loans"] - row["principal"]
        if not -1 <= interest <= 2000:
            raise Rejected(f"official.json: bank loans {year} do not agree with the balance sheet ({interest:,.2f})")
        if abs(row["debt"] / row["base"] * 100 - row["debt_pct"]) > 0.006:
            raise Rejected(f"official.json: debt ratio {year} does not agree with the debt and the current revenues of {year - 1}")
        if year - 1 in budget and year not in OTHER_BASE and abs(row["base"] - budget[year - 1]["current_revenues"]) > 1:
            raise Rejected(f"official.json: debt ratio {year} is not from the current revenues of {year - 1}")
    for total in official["budget_totals"]["rows"]:
        for side in ("revenues", "expenses"):
            parts = budget[total["year"]][f"current_{side}"] + budget[total["year"]][f"capital_{side}"] + total[f"financial_{side}"]
            if abs(parts - total[side]) > 2:
                raise Rejected(f"official.json: {side} {total['year']} do not add up ({parts:,.2f} and {total[side]:,.2f})")
    account = official["account"]
    year = account["year"]
    if year != max(by_year):
        raise Rejected("official.json: account is not from the last year")
    # The principal paid includes the housing fund loan, which is not part of the debt by law
    principal = {r["year"]: r["principal"] for r in official["statutory_debt"]["rows"]}
    left = principal[year - 1] + account["housing_fund_loan_previous"] + account["loans_received"] - account["principal_paid"]
    if abs(left - principal[year] - account["housing_fund_loan"]) > 2:
        raise Rejected(f"official.json: loans received and principal paid in {year} do not explain the change of the loans")
    planned = sum(account[k] for k in ("debt_september", "new_csob_loan", "loan_limit_eib", "loan_limit_csob"))
    if abs(planned - account["debt_with_undrawn_loans"]) > 1:
        raise Rejected(f"official.json: debt {year} with the loans not drawn yet does not add up")
    fund = account["reserve_fund_start"] + account["reserve_fund_added"] - account["reserve_fund_used"]
    if abs(fund - account["reserve_fund_end"]) > 1:
        raise Rejected(f"official.json: reserve fund {year} does not add up")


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
