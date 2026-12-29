"""Collect the figures of Prešov: statements from the register, budgets from official.json.

The yearly budgets, the debt by law and the half-year report are typed in from PDF documents.
The debt is checked against the balance sheets and against the current revenues.
"""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from common import register  # noqa: E402
from common.checks import Rejected  # noqa: E402
from common.official import build_budget  # noqa: E402

FOLDER = Path(__file__).resolve().parent
ICO, RUZ_ID = "00327646", 2217
MICRO_TEMPLATE = 687  # Úč MÚJ, the short statement of the smallest companies

# All companies where the city has at least 45 %, the contributory organisation and both homes for
# seniors. The other budgetary organisations are schools and a leisure centre. The water company
# (8.04 %) has no statement for 2025 that can be read by a machine.
ENTITIES = [
    {"ico": "31718922", "ruz_id": 176168, "name": "Dopravný podnik mesta Prešov, a. s.", "role": "mestská hromadná doprava (100 % mesto)", "kind": "company"},
    {"ico": "31718914", "ruz_id": 167069, "name": "Technické služby mesta Prešov, a. s.", "role": "cesty, zeleň, odpad, cintoríny (100 % mesto)", "kind": "company"},
    {"ico": "31722814", "ruz_id": 145915, "name": "PREŠOV REAL, s. r. o.", "role": "správa bytov a nebytových priestorov (100 % mesto)", "kind": "company"},
    {"ico": "55472672", "ruz_id": 2186321, "name": "Mestský podnik služieb Prešov, s. r. o.", "role": "verejné osvetlenie a iné služby pre mesto (100 % mesto)", "kind": "company"},
    {"ico": "36503975", "ruz_id": 93040, "name": "FC TATRAN Prešov, a. s.", "role": "futbalový klub (100 % mesto)", "kind": "company"},
    {"ico": "31718523", "ruz_id": 154536, "name": "SPRAVBYTKOMFORT, a. s., Prešov", "role": "teplo a správa bytov (45 % mesto)", "kind": "company"},
    {"ico": "00187437", "ruz_id": 7353, "name": "Park kultúry a oddychu", "role": "kultúra (príspevková org.)", "kind": "org"},
    {"ico": "00691976", "ruz_id": 18181, "name": "Zariadenie pre seniorov Harmónia", "role": "starostlivosť o seniorov (rozpočtová org.)", "kind": "org"},
    {"ico": "00692000", "ruz_id": 29338, "name": "Zariadenie pre seniorov Náruč", "role": "starostlivosť o seniorov (rozpočtová org.)", "kind": "org"},
]
STADIUM = {"ico": "50494970", "ruz_id": 1659609, "name": "FUTBAL TATRAN ARÉNA, s. r. o.", "role": "futbalový štadión (100 % mesto)", "kind": "company"}


def micro_company(ent: dict, stored: bool) -> dict:
    """The last statement of a company that files the short form, which register.entity_rows does not read."""
    unit = register.entity(ent["ruz_id"], ent["ico"], stored)
    filed = [register.ruz_json(f"uctovna-zavierka?id={i}", f"uz_{i}", stored) for i in unit["idUctovnychZavierok"]]
    latest = max(filed, key=lambda z: (z["obdobieOd"], z.get("datumPodania", ""), z["id"]))
    reports = [register.ruz_json(f"uctovny-vykaz?id={i}", f"uv_{i}", stored) for i in latest["idUctovnychVykazov"]]
    report = next((v for v in reports if v.get("idSablony") == MICRO_TEMPLATE and v.get("obsah", {}).get("tabulky")), None)
    year = int(latest["obdobieOd"][:4])
    if not report:
        raise Rejected(f"missing Úč MÚJ statement for {ent['name']} ({year})")
    assets, liabilities, result = zip(register.template(MICRO_TEMPLATE, stored)["tabulky"], report["obsah"]["tabulky"])

    def value(table: tuple[dict, dict], **row: str) -> float:
        return round(register.table_row_value(*table, col_idx=0, **row), 2)

    return {
        **ent,
        "year": year,
        "filed": latest.get("datumPodania", ""),
        "assets": value(assets, prefix="SPOLU MAJETOK"),
        "equity": value(liabilities, code="A."),
        "bank_loans": round(value(liabilities, prefix="Dlhodobé bankové úvery") + value(liabilities, prefix="Bežné bankové úvery"), 2),
        "revenues": value(result, prefix="Výnosy z hospodárskej činnosti spolu"),
        "net_result": value(result, prefix="Výsledok hospodárenia za účtovné obdobie po zdanení"),
    }


def agree(label: str, one: float, other: float, tolerance: float = 0.05) -> None:
    if abs(one - other) > tolerance:
        raise Rejected(f"official.json: {label} does not agree ({one:,.2f} and {other:,.2f})")


def check_official(official: dict, indiv: list[dict]) -> None:
    """The figures typed in by hand must agree with the register and with each other."""
    by_year = {r["year"]: r for r in indiv}
    debts = official["statutory_debt"]
    base = {r["year"]: r["current_revenues"] for r in official["budget_years"]["rows"]}
    base[2013] = debts["current_revenues_2013"]
    for year, extra in debts["unbudgeted_revenues"].items():
        base[int(year)] += extra
    for row in debts["rows"]:
        year = row["year"]
        parts = row["bank_loans"] + row["assigned_claims"] + row["state_aid"] + row["other_loans"]
        agree(f"sum of the debt {year}", parts, row["debt"])
        # The balance sheet has the interest of the last days of the year among the loans
        agree(
            f"debt to banks {year} and the balance sheet",
            row["bank_loans"] + row["assigned_claims"] + row["accrued_interest"],
            by_year[year]["bank_loans"],
        )
        agree(f"debt to the state {year} and the balance sheet", row["state_aid"], by_year[year]["state_loans"])
        agree(f"debt ratio {year}", row["debt"] / base[year - 1] * 100, row["debt_pct"], 0.006)
    a, last = official["account"], debts["rows"][-1]
    if not a["year"] == last["year"] == max(by_year):
        raise Rejected("official.json: account or debt is not from the last year")
    paid = a["bank_principal_paid"] + a["claims_principal_paid"] + a["state_principal_paid"]
    agree(f"debt after the loans and payments of {a['year']}", debts["rows"][-2]["debt"] + a["loans_received"] - paid, last["debt"])
    used = a["reserve_fund_stadium"] + a["reserve_fund_transport"]
    agree(f"reserve fund {a['year']}", a["reserve_fund_start"] + a["reserve_fund_added"] - used, a["reserve_fund_end"])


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
            "entities": register.sort_entities([*register.entity_rows(ENTITIES, args.stored), micro_company(STADIUM, args.stored)]),
        },
    )


if __name__ == "__main__":
    main()
