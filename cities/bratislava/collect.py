"""Collect the figures of Bratislava: statements from the register, budgets from official.json.

The city has no budget portal. Its yearly budgets are typed in from PDF documents and
checked against the balance sheets and Open Data Bratislava.
"""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import urllib.parse

from common import register  # noqa: E402
from common.checks import Rejected  # noqa: E402

FOLDER = Path(__file__).resolve().parent
RAW = register.RAW / "bratislava"
ICO, RUZ_ID = "00603481", 10882
ARCGIS = "https://services8.arcgis.com/pRlN1m0su5BYaFAS/arcgis/rest/services/"
OPEN_BUDGET = {"revenues": "Klasifikácia_príjmov", "expenses": "Klasifikácia_výdavkov_mesta_Bratislava_podľa_záverečného_účtu"}
POLICE = "Príjmy_a_rast_príjmov_Mestskej_polície_hlavného_mesta_SR_Bratislavy"

# Companies where the city has at least 35 % and all 13 contributory organisations. The transport
# company files only a PDF, so its figures are in data/official.json.
ENTITIES = [
    {"ico": "35850370", "ruz_id": 572535, "name": "Bratislavská vodárenská spoločnosť, a. s.", "role": "voda a kanalizácia (59,28 % mesto)", "kind": "company"},
    {"ico": "00681300", "ruz_id": 18588, "name": "Odvoz a likvidácia odpadu, a. s. (OLO)", "role": "odvoz odpadu a spaľovňa (100 % mesto)", "kind": "company"},
    {"ico": "54302102", "ruz_id": 2051377, "name": "Technické siete Bratislava, a. s.", "role": "verejné osvetlenie a optická sieť (100 % mesto)", "kind": "company"},
    {"ico": "35949473", "ruz_id": 109273, "name": "Bratislavská integrovaná doprava, a. s.", "role": "spoločné cestovné lístky v kraji (35 % mesto)", "kind": "company"},
    {"ico": "35732881", "ruz_id": 371160, "name": "METRO Bratislava, a. s.", "role": "príprava dopravných stavieb (66 % mesto)", "kind": "company"},
    {"ico": "35847689", "ruz_id": 549867, "name": "Bratislavská spoločnosť pre správu majetku", "role": "prenájom areálu a depozitáre (100 % mesto)", "kind": "company"},
    {"ico": "35738880", "ruz_id": 381999, "name": "PAAS, s. r. o.", "role": "mestský parkovací systém (100 % mesto)", "kind": "company"},
    {"ico": "54288801", "ruz_id": 2051057, "name": "MKK Grössling, s. r. o.", "role": "obnova kúpeľov Grössling (68 % mesto)", "kind": "company"},
    {"ico": "31404693", "ruz_id": 172427, "name": "Halbart-Slovakia, a. s.", "role": "50 % mesto", "kind": "company"},
    {"ico": "00698393", "ruz_id": 12939, "name": "Generálny investor Bratislavy", "role": "príprava a riadenie stavieb (príspevková org.)", "kind": "org"},
    {"ico": "17330190", "ruz_id": 312439, "name": "MARIANUM – Pohrebníctvo mesta Bratislavy", "role": "cintoríny a pohreby (príspevková org.)", "kind": "org"},
    {"ico": "54656885", "ruz_id": 2067737, "name": "Komunálny podnik Bratislavy", "role": "čistenie, zeleň a zimná údržba (príspevková org.)", "kind": "org"},
    {"ico": "55365493", "ruz_id": 2157930, "name": "Bratislavské centrum služieb", "role": "služby pre mestské organizácie (príspevková org.)", "kind": "org"},
    {"ico": "30794544", "ruz_id": 624594, "name": "Bratislavské kultúrne a informačné stredisko", "role": "podujatia a turistické informácie (príspevková org.)", "kind": "org"},
    {"ico": "00179752", "ruz_id": 826, "name": "Galéria mesta Bratislavy", "role": "galéria (príspevková org.)", "kind": "org"},
    {"ico": "00179736", "ruz_id": 13496, "name": "Mestská knižnica v Bratislave", "role": "knižnica (príspevková org.)", "kind": "org"},
    {"ico": "30808901", "ruz_id": 440186, "name": "Mestské lesy v Bratislave", "role": "lesopark (príspevková org.)", "kind": "org"},
    {"ico": "00602841", "ruz_id": 31205, "name": "Mestský ústav ochrany pamiatok", "role": "ochrana pamiatok (príspevková org.)", "kind": "org"},
    {"ico": "52324940", "ruz_id": 1837596, "name": "Metropolitný inštitút Bratislavy", "role": "územné plánovanie a verejné priestory (príspevková org.)", "kind": "org"},
    {"ico": "00179744", "ruz_id": 5012, "name": "Múzeum mesta Bratislavy", "role": "múzeum (príspevková org.)", "kind": "org"},
    {"ico": "00179663", "ruz_id": 17279, "name": "Správa telovýchovných a rekreačných zariadení", "role": "športoviská a kúpaliská (príspevková org.)", "kind": "org"},
    {"ico": "00179710", "ruz_id": 28682, "name": "Zoologická záhrada Bratislava", "role": "zoo (príspevková org.)", "kind": "org"},
]

def load_open_budget(stored: bool) -> dict[int, dict[str, float]]:
    """Yearly totals of the closing accounts from Open Data Bratislava."""
    fields = {
        "revenues": {"BEZNE_PRIJMY": "current_revenues", "KAPITALOVE__PRIJMY": "capital_revenues"},
        "expenses": {"BEZNE_VYDAVKY": "current_expenses", "KAPITALOVE_VYDAVKY": "capital_expenses"},
    }
    query = urllib.parse.urlencode({"where": "1=1", "outFields": "*", "returnGeometry": "false", "f": "json"})
    years: dict[int, dict[str, float]] = {}
    for side, service in OPEN_BUDGET.items():
        url = f"{ARCGIS}{urllib.parse.quote(service)}/FeatureServer/0/query?{query}"
        reply = json.loads(register.fetch_bytes(url, RAW / f"open_{side}.json", stored))
        if not reply.get("features"):
            raise Rejected(f"no rows in {service}")
        for feature in reply["features"]:
            row = feature["attributes"]
            years.setdefault(int(row["ROK"]), {}).update(
                {name: register.parse_amount(row[field]) for field, name in fields[side].items()}
            )
    return years


def load_police_fines(stored: bool) -> dict[int, float]:
    """Fines collected by the city police, by year, from Open Data Bratislava."""
    query = urllib.parse.urlencode({"where": "1=1", "outFields": "ROK,POKUTY", "returnGeometry": "false", "f": "json"})
    url = f"{ARCGIS}{urllib.parse.quote(POLICE)}/FeatureServer/0/query?{query}"
    rows = json.loads(register.fetch_bytes(url, RAW / "open_police.json", stored)).get("features")
    if not rows:
        raise Rejected(f"no rows in {POLICE}")
    return {int(r["attributes"]["ROK"]): register.parse_amount(r["attributes"]["POKUTY"]) for r in rows}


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
        for key in ("approved", "amended"):
            check(f"{side} {key}", result[side]["total"][key], b["totals"][key])
        check(f"{side} executed", result[side]["total"]["executed"], b["totals"][f"{side}_executed"])
    for kind in ("current", "capital"):
        for key in keys:
            # The report rounds the programs to euros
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


def check_official(official: dict, indiv: list[dict], open_budget: dict[int, dict[str, float]]) -> None:
    """The figures typed in by hand must agree with the register and with the open data."""
    by_year = {r["year"]: r for r in indiv}
    budget = {r["year"]: r for r in official["budget_years"]["rows"]}
    for row in official["statutory_debt"]["rows"]:
        year = row["year"]
        register = by_year[year]["bank_loans"] + by_year[year]["state_loans"] - row.get("excluded_loans", 0)
        if abs(register - row["debt"]) > 1:
            raise Rejected(f"official.json: debt {year} does not agree with the balance sheet ({register - row['debt']:,.0f})")
        if year - 1 in budget and abs(row["debt"] / budget[year - 1]["current_revenues"] * 100 - row["debt_pct"]) > 0.01:
            raise Rejected(f"official.json: debt ratio {year} does not agree with the current revenues of {year - 1}")
    for year, row in open_budget.items():
        for name, value in row.items():
            if year in budget and abs(budget[year][name] - value) > 1.5:
                raise Rejected(f"official.json: {name} {year} does not agree with Open Data Bratislava")
    transport = official["transport_company"]
    if transport["year"] != max(by_year):
        raise Rejected("official.json: transport_company is not from the last year")


def main() -> None:
    args = register.arguments(__doc__)
    official = json.loads((FOLDER / "official.json").read_text(encoding="utf-8"))
    history = official["budget_years"]["rows"]
    indiv, kons = register.city_statements(RUZ_ID, ICO, args.stored)
    check_official(official, indiv, load_open_budget(args.stored))
    transport = {
        "name": "Dopravný podnik Bratislava, a. s.",
        "ico": "00492736",
        "ruz_id": 13559,
        "role": "mestská hromadná doprava (100 % mesto)",
        "kind": "company",
        "filed": "",
        **{k: v for k, v in official["transport_company"].items() if k != "note"},
    }
    # The statutory debt, without the state fund loan of 2023 that the law and later balance sheets leave out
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
            "results": [{**r, "result": r["current"] + r["capital"]} for r in results],
            "fines": load_police_fines(args.stored),
            "budget": build_budget(official),
            "entities": register.sort_entities([transport, *register.entity_rows(ENTITIES, args.stored)]),
        },
    )


if __name__ == "__main__":
    main()
