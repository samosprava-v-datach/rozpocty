"""Collect the figures of Košice: statements from the register, budgets from official.json.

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
ICO, RUZ_ID = "00691135", 25709

# Companies where the city has at least 49 %, all 5 contributory organisations and the social
# services centre. The other budgetary organisations are 61 schools and school facilities. The water
# company (20.44 %) has no statement for 2025 that can be read by a machine.
ENTITIES = [
    {"ico": "31701914", "ruz_id": 160897, "name": "Dopravný podnik mesta Košice, a. s.", "role": "mestská hromadná doprava (100 % mesto)", "kind": "company"},
    {"ico": "31679692", "ruz_id": 174111, "name": "Tepelné hospodárstvo, s. r. o., Košice (TEHO)", "role": "teplo a teplá voda (100 % mesto)", "kind": "company"},
    {"ico": "44518684", "ruz_id": 573789, "name": "Bytový podnik mesta Košice, s. r. o.", "role": "správa bytov a budov (100 % mesto)", "kind": "company"},
    {"ico": "31672981", "ruz_id": 173784, "name": "Mestské lesy Košice, a. s.", "role": "lesy v okolí mesta (100 % mesto)", "kind": "company"},
    {"ico": "47845660", "ruz_id": 1560923, "name": "Košická futbalová aréna, a. s.", "role": "futbalový štadión (99,6 % mesto)", "kind": "company"},
    {"ico": "50152742", "ruz_id": 1609930, "name": "NTC Košice, a. s.", "role": "športoviská (49 % mesto)", "kind": "company"},
    {"ico": "17078202", "ruz_id": 290900, "name": "Správa mestskej zelene v Košiciach", "role": "parky a zeleň (príspevková org.)", "kind": "org"},
    {"ico": "42323975", "ruz_id": 1460622, "name": "K 13 – Košické kultúrne centrá", "role": "kultúra (príspevková org.)", "kind": "org"},
    {"ico": "00083089", "ruz_id": 30609, "name": "Zoologická záhrada Košice", "role": "zoo (príspevková org.)", "kind": "org"},
    {"ico": "31996361", "ruz_id": 156009, "name": "Psychosociálne centrum", "role": "sociálne služby (príspevková org.)", "kind": "org"},
    {"ico": "00189006", "ruz_id": 5278, "name": "Knižnica pre mládež mesta Košice", "role": "knižnica (príspevková org.)", "kind": "org"},
    {"ico": "00696871", "ruz_id": 9068, "name": "Stredisko sociálnej pomoci mesta Košice", "role": "starostlivosť o seniorov (rozpočtová org.)", "kind": "org"},
]


def check_official(official: dict, indiv: list[dict]) -> None:
    """The figures typed in by hand must agree with the register."""
    by_year = {r["year"]: r for r in indiv}
    budget = {r["year"]: r for r in official["budget_years"]["rows"]}
    for row in official["statutory_debt"]["rows"]:
        year = row["year"]
        loans = by_year[year]["bank_loans"] + by_year[year]["state_loans"] + row["other_loans"]
        if abs(loans - row["debt"]) > 1:
            raise Rejected(f"official.json: debt {year} does not agree with the balance sheet ({loans - row['debt']:,.0f})")
        # The city published 24.00 % for 2025, the calculation gives 24.04 %
        if year - 1 in budget and abs(row["debt"] / budget[year - 1]["current_revenues"] * 100 - row["debt_pct"]) > 0.05:
            raise Rejected(f"official.json: debt ratio {year} does not agree with the current revenues of {year - 1}")
    if official["account"]["year"] != max(by_year):
        raise Rejected("official.json: account is not from the last year")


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
