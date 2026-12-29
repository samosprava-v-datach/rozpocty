"""Collect the figures of Žilina: statements from the register, budgets from official.json.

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
ICO, RUZ_ID = "00321796", 6534

# All companies with a city share, both contributory organisations, the seniors' home and the office
# of the chief architect. The other 36 budgetary organisations are schools and school facilities.
ENTITIES = [
    {"ico": "36007099", "ruz_id": 371219, "name": "Dopravný podnik mesta Žiliny, s. r. o.", "role": "mestská hromadná doprava (100 % mesto)", "kind": "company"},
    {"ico": "46931317", "ruz_id": 1217035, "name": "Správa športových zariadení mesta Žilina, s. r. o.", "role": "športoviská (100 % mesto)", "kind": "company"},
    {"ico": "53946600", "ruz_id": 2012592, "name": "Technické služby mesta Žilina, s. r. o.", "role": "osvetlenie, zeleň, verejné priestranstvá (100 % mesto)", "kind": "company"},
    {"ico": "46723994", "ruz_id": 1229277, "name": "ŽILBYT, s. r. o.", "role": "správa bytov a nebytových priestorov (100 % mesto)", "kind": "company"},
    {"ico": "54232813", "ruz_id": 2034100, "name": "Mestský sociálny podnik Žilina, s. r. o.", "role": "sociálny podnik (100 % mesto)", "kind": "company"},
    {"ico": "56945710", "ruz_id": 2422166, "name": "Developerská spoločnosť mesta Žilina, s. r. o.", "role": "vznikla v apríli 2025 (100 % mesto)", "kind": "company"},
    {"ico": "36672297", "ruz_id": 590461, "name": "Severoslovenské vodárne a kanalizácie, a. s.", "role": "voda a kanalizácia (26,55 % mesto)", "kind": "company"},
    {"ico": "31590250", "ruz_id": 167254, "name": "Žilinské komunikácie, a. s.", "role": "komunálne služby (19,64 % mesto)", "kind": "company"},
    {"ico": "51110369", "ruz_id": 1721026, "name": "Integrovaná doprava Žilinského a Trenčianskeho kraja, s. r. o.", "role": "organizátor integrovanej dopravy (15 % mesto)", "kind": "company"},
    {"ico": "30229839", "ruz_id": 443346, "name": "Mestské divadlo Žilina", "role": "divadlo (príspevková org.)", "kind": "org"},
    {"ico": "53947002", "ruz_id": 2001283, "name": "Mestská knižnica Žilina", "role": "knižnica, od roku 2026 Mestská kultúra Žilina (príspevková org.)", "kind": "org"},
    {"ico": "00647713", "ruz_id": 11349, "name": "Úsmev – zariadenie pre seniorov", "role": "starostlivosť o seniorov (rozpočtová org.)", "kind": "org"},
    {"ico": "53001508", "ruz_id": 1898996, "name": "Útvar hlavného architekta mesta Žilina", "role": "územný rozvoj a architektúra (rozpočtová org.)", "kind": "org"},
    {"ico": "36416754", "ruz_id": 268976, "name": "Žilina Invest, s. r. o.", "role": "pozemky a infraštruktúra pre závody Kia a Mobis (51 % mesto)", "kind": "company"},
    {"ico": "55834191", "ruz_id": 2233292, "name": "Energetická spoločnosť mesta Žilina, s. r. o.", "role": "energetické služby (100 % mesto)", "kind": "company"},
]


def check_official(official: dict, indiv: list[dict]) -> None:
    """The figures typed in by hand must agree with the register and with each other."""

    def check(label: str, one: float, other: float, tolerance: float = 0.02) -> None:
        if abs(one - other) > tolerance:
            raise Rejected(f"official.json: {label} ({one:,.2f} and {other:,.2f})")

    by_year = {r["year"]: r for r in indiv}
    budget = {r["year"]: r for r in official["budget_years"]["rows"]}
    debts = {r["year"]: r for r in official["statutory_debt"]["rows"]}
    for year, r in budget.items():
        result = r["current_revenues"] - r["current_expenses"] + r["capital_revenues"] - r["capital_expenses"]
        check(f"budget {year} does not add up", result, r["result"])
    for year, row in debts.items():
        loans = by_year[year]["bank_loans"] + by_year[year]["state_loans"] + row["other_loans"]
        check(f"debt {year} does not agree with the balance sheet", loans, row["debt"], 1)
        # Without the prefinancing of 2015 only accrued interest is left
        interest = -row["other_loans"] - row.get("prefinancing", 0)
        if not 0 <= round(interest, 2) < 50_000:
            raise Rejected(f"official.json: other loans {year} are not explained ({interest:,.2f})")
        if "supplier_loan" in row:
            check(f"debt {year} is not the sum of its loans", row["published_debt"] + row["supplier_loan"], row["debt"])
            check(f"published debt ratio {year}", row["published_debt"] / row["base"] * 100, row["published_pct"], 0.0051)
        check(f"debt ratio {year}", row["debt"] / row["base"] * 100, row["debt_pct"], 0.0051)
        if year - 1 in budget:
            # Up to 2017 the city added revenues outside of the budget to the current revenues
            outside = row["base"] - budget[year - 1]["current_revenues"]
            if "outside_budget" in row:
                check(f"debt ratio {year}, revenues outside of the budget", outside, row["outside_budget"])
            if not (0 < outside < 4_000_000 if year <= 2018 else abs(outside) <= 0.02):
                raise Rejected(f"official.json: debt ratio {year} does not use the current revenues of {year - 1} ({outside:,.2f})")
    account, now, last = official["account"], official["budget"], max(by_year)
    if account["year"] != last:
        raise Rejected("official.json: account is not from the last year")
    check(f"debt {last} does not follow from the loans", debts[last - 1]["debt"] + account["loans_received"] - account["principal_paid"], debts[last]["debt"])
    if now["year"] == last + 1:
        check(f"debt {now['until']} does not follow from the loans", debts[last]["debt"] + now["loans_received"] - now["principal_paid"], now["debt"])
        latest = now["debt_latest"]
        check(f"debt ratio {latest['date']}", latest["debt"] / budget[last]["current_revenues"] * 100, latest["debt_pct"], 0.0051)


def main() -> None:
    args = register.arguments(__doc__)
    official = json.loads((FOLDER / "official.json").read_text(encoding="utf-8"))
    history = official["budget_years"]["rows"]
    debts = official["statutory_debt"]["rows"]
    indiv, kons = register.city_statements(RUZ_ID, ICO, args.stored)
    check_official(official, indiv)
    register.add_debt(
        indiv,
        {r["year"]: r["debt"] for r in debts},
        {r["year"]: r["residents"] for r in official["residents"]["rows"]},
    )
    register.write_finance(
        FOLDER,
        {
            "individual": indiv,
            "consolidated": kons,
            "limits": [{"year": r["year"], "debt_pct": r["debt_pct"]} for r in debts],
            "history": [{k: v for k, v in r.items() if k != "result"} for r in history],
            "results": [
                {
                    "year": r["year"],
                    "current": round(r["current_revenues"] - r["current_expenses"], 2),
                    "capital": round(r["capital_revenues"] - r["capital_expenses"], 2),
                    "result": r["result"],
                }
                for r in history
            ],
            "fines": {r["year"]: r["fines"] for r in history},
            "budget": build_budget(official),
            "entities": register.entity_rows(ENTITIES, args.stored),
        },
    )


if __name__ == "__main__":
    main()
