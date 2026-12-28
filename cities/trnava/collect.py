"""Collect the figures of Trnava: statements from the register, budgets from the eGov portal of the city.

Item rows of the budget portal can name natural persons, so they are dropped before
anything is stored.
"""

from datetime import date
from html import unescape
import http.cookiejar
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from common import register  # noqa: E402
from common.checks import Rejected  # noqa: E402

FOLDER = Path(__file__).resolve().parent
RAW = register.RAW / "trnava"
ICO, RUZ_ID = "00313114", 5170
EGOV_BUDGET_URL = "https://egov.trnava.sk/default.aspx?NavigationState=801:0:"
EGOV_FIELD = "Portal1$part2029$"
EGOV_POP_URL = "https://egov.trnava.sk/Default.aspx?NavigationState=880:0::plac2009:_144107_5_1"
NOTHING = {"approved": 0.0, "amended": 0.0, "executed": 0.0, "pct": 0.0}

# All companies with a city share and all contributory organisations, plus the seniors' home.
# The other 11 budgetary organisations are schools; their total is in official.json.
ENTITIES = [
    {"ico": "36252484", "ruz_id": 570266, "name": "Trnavská vodárenská spoločnosť, a. s. (TAVOS)", "role": "voda a kanalizácia (29,68 % mesto)", "kind": "company"},
    {"ico": "36277215", "ruz_id": 131396, "name": "STEFE Trnava, s. r. o.", "role": "teplo a správa bytov (50 % mesto)", "kind": "company"},
    {"ico": "31449697", "ruz_id": 152991, "name": "FCC Trnava, s. r. o.", "role": "odvoz odpadu a skládka (50 % mesto)", "kind": "company"},
    {"ico": "44102771", "ruz_id": 337799, "name": "TT-IT, s. r. o.", "role": "IT služby pre mesto (100 % mesto)", "kind": "company"},
    {"ico": "36219681", "ruz_id": 381783, "name": "Mestská televízia Trnava, s. r. o.", "role": "mestská televízia (100 % mesto)", "kind": "company"},
    {"ico": "45887675", "ruz_id": 1002589, "name": "Mestské stavby Trnava, s. r. o.", "role": "pozemky a výstavba (100 % mesto)", "kind": "company"},
    {"ico": "00598135", "ruz_id": 12209, "name": "Mestské služby mesta Trnava", "role": "zeleň, cesty, športoviská (príspevková org.)", "kind": "org"},
    {"ico": "53041984", "ruz_id": 1917626, "name": "Správa majetku mesta Trnava", "role": "športoviská, plaváreň, trhovisko (príspevková org.)", "kind": "org"},
    {"ico": "53740408", "ruz_id": 1989626, "name": "Zaži v Trnave – MKS", "role": "kultúra a cestovný ruch (príspevková org.)", "kind": "org"},
    {"ico": "17639760", "ruz_id": 304813, "name": "Stredisko sociálnej starostlivosti", "role": "sociálne služby (príspevková org.)", "kind": "org"},
    {"ico": "34000208", "ruz_id": 424933, "name": "ZUŠ M. Schneidera-Trnavského", "role": "základná umelecká škola (príspevková org.)", "kind": "org"},
    {"ico": "56915276", "ruz_id": 2432766, "name": "GenT", "role": "mládežnícke klubovne, vznikla v máji 2025 (príspevková org.)", "kind": "org"},
    {"ico": "00611972", "ruz_id": 25004, "name": "Zariadenie pre seniorov v Trnave", "role": "starostlivosť o seniorov (rozpočtová org.)", "kind": "org"},
]


def parse_sk_euro(text: str) -> float:
    cleaned = text.replace("€", "").replace("\u00a0", "").replace(" ", "").replace(".", "").replace(",", ".").strip()
    return float(cleaned)


def parse_sk_pct(text: str) -> float:
    return float(text.replace("%", "").replace("\u00a0", "").replace(" ", "").replace(",", ".").strip())


def load_population(stored: bool) -> dict[int, int]:
    body = register.fetch_bytes(EGOV_POP_URL, RAW / "population.xml", stored)
    root = ET.fromstring(body)
    columns = [c.get("name", "").strip() for c in root.iter("column")]
    if "Rok" not in columns or "Počet občanov spolu" not in columns:
        raise Rejected("population.xml missing expected columns")
    year_i = columns.index("Rok")
    pop_i = columns.index("Počet občanov spolu")
    result: dict[int, int] = {}
    for row in root.iter("row"):
        yr = int(re.sub(r"\s+", "", row.get(f"col_{year_i}", "")))
        pop = int(re.sub(r"\s+", "", row.get(f"col_{pop_i}", "")))
        result[yr] = pop
    if not result:
        raise Rejected("population.xml has no rows")
    return result


def egov_rows(html: str) -> list[list[str]]:
    """Totals (5 cells) and classification rows (7 cells). Item rows (9 cells) can name persons."""
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.I | re.S):
        cells = [
            re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", "", td))).strip()
            for td in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.I | re.S)
        ]
        if len(cells) in (5, 7) and any("€" in c for c in cells):
            rows.append(cells)
    return rows


def egov_selected_year(html: str) -> int:
    match = re.search(r'<option selected="selected" value="(20\d{2})">', html)
    if not match:
        raise Rejected("could not determine selected year on eGov budget page")
    return int(match.group(1))


def fetch_egov_year(year: int | None) -> tuple[int, list[list[str]]]:
    """Expanded budget of a year, or of the year the portal opens with."""
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    opener.addheaders = [("User-Agent", "samosprava-v-datach")]
    html = opener.open(EGOV_BUDGET_URL, timeout=30).read().decode("utf-8")

    def post(target: str, **extra: str) -> str:
        fields = {}
        for tag in re.findall(r'<input[^>]+type="hidden"[^>]*>', html, re.I):
            name, value = re.search(r'name="([^"]+)"', tag), re.search(r'value="([^"]*)"', tag)
            if name:
                fields[name.group(1)] = unescape(value.group(1)) if value else ""
        fields |= {"__EVENTTARGET": EGOV_FIELD + target, "__EVENTARGUMENT": "", EGOV_FIELD + "CboOrg": "0"}
        fields |= {EGOV_FIELD + key: value for key, value in extra.items()}
        body = urllib.parse.urlencode(fields).encode("utf-8")
        return opener.open(EGOV_BUDGET_URL, data=body, timeout=120).read().decode("utf-8")

    selected = egov_selected_year(html)
    year = year or selected
    if year != selected:
        html = post("CboRok", CboRok=str(year))
    html = post("chkExpand", CboRok=str(year), chkExpand="on")
    if egov_selected_year(html) != year:
        raise Rejected(f"eGov portal returned another year than {year}")
    return year, egov_rows(html)


def load_egov_years(stored: bool) -> dict[int, list[list[str]]]:
    path = lambda year: RAW / f"egov_budget_{year}.json"
    if stored:
        cached = sorted(int(p.stem[-4:]) for p in RAW.glob("egov_budget_20*.json"))
        if not cached or cached != list(range(register.FIRST_YEAR, cached[-1] + 1)):
            raise Rejected("missing cached budget years, run without --stored")
        return {year: json.loads(path(year).read_text(encoding="utf-8")) for year in cached}

    current, rows = fetch_egov_year(None)
    result = {current: rows}
    for year in range(register.FIRST_YEAR, current):
        # The books of older years are closed
        if year < current - 1 and path(year).exists():
            result[year] = json.loads(path(year).read_text(encoding="utf-8"))
        else:
            result[year] = fetch_egov_year(year)[1]
    RAW.mkdir(parents=True, exist_ok=True)
    for year, rows in result.items():
        path(year).write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    return dict(sorted(result.items()))


SECTIONS = {
    "Bežné príjmy": ("revenues", "current"),
    "Kapitálové príjmy": ("revenues", "capital"),
    "Finančné operácie príjmy": ("revenues", "financial"),
    "Bežné výdavky": ("expenses", "current"),
    "Kapitálové výdavky": ("expenses", "capital"),
    "Finančné operácie výdavky": ("expenses", "financial"),
}


def parse_budget(year: int, rows: list[list[str]]) -> dict:
    def amounts(cells: list[str]) -> dict:
        approved, amended, executed = (round(parse_sk_euro(c), 2) for c in cells[-4:-1])
        return {"approved": approved, "amended": amended, "executed": executed, "pct": parse_sk_pct(cells[-1])}

    def add(target: dict, part: dict) -> None:
        for key in ("approved", "amended", "executed"):
            target[key] = round(target.get(key, 0.0) + part[key], 2)

    def check(label: str, parts: list[dict], total: dict) -> None:
        for key in ("approved", "amended", "executed"):
            if abs(sum(p[key] for p in parts) - total[key]) > 0.05:
                raise Rejected(f"eGov budget {year}: {label} does not add up ({key})")

    totals: list[dict] = []
    sections: dict[str, dict[str, dict]] = {"revenues": {}, "expenses": {}}
    codes: dict[tuple[str, str, str], float] = {}
    programs: dict[int, dict] = {}
    program_parts: dict[str, list[dict]] = {"current": [], "capital": [], "financial": []}
    capital_subprograms: list[dict] = []
    side = kind = program_name = ""
    for cells in rows:
        head = cells[0]
        if head == "Príjmy – Výdavky":
            break
        row = amounts(cells)
        if head == "Celkom":
            totals.append(row)
        elif head in SECTIONS:
            side, kind = SECTIONS[head]
            sections[side][kind] = row
        elif match := re.match(r"PROGRAM\s+(\d+)\s*:\s*(.+)", head, re.I):
            program_name = match.group(2)
            program_parts[kind].append(row)
            if kind != "financial":
                code = int(match.group(1))
                program = programs.setdefault(code, {"code": code, "name": program_name, "capital": NOTHING})
                add(program, row)
                if kind == "capital":
                    program["capital"] = row
        elif len(cells) == 7 and re.fullmatch(r"\d{3}", cells[1]):
            key = (side, kind, cells[1])
            codes[key] = round(codes.get(key, 0.0) + row["executed"], 2)
        elif len(cells) == 7 and re.fullmatch(r"\d{0,2}", cells[1]) and (side, kind) == ("expenses", "capital"):
            # A program without subprograms, such as the city police, has one unnamed row
            capital_subprograms.append({"name": cells[2] or program_name, **row})

    if len(totals) != 2 or any(len(s) != 3 for s in sections.values()):
        raise Rejected(f"eGov budget {year}: missing totals or sections")
    for name, total in zip(sections, totals):
        check(name, list(sections[name].values()), total)
        sections[name]["total"] = total
    for name, parts in program_parts.items():
        check(f"programs ({name})", parts, sections["expenses"][name])
    check("capital subprograms", capital_subprograms, sections["expenses"]["capital"])

    for program in programs.values():
        program["pct"] = round(program["executed"] / program["amended"] * 100, 1) if program["amended"] else 0.0
    return {
        "year": year,
        **sections,
        "codes": codes,
        "programs": sorted(programs.values(), key=lambda p: -p["executed"]),
        "capital_items": sorted(
            capital_subprograms, key=lambda x: -max(x["approved"], x["amended"], x["executed"])
        ),
    }


def budget_history(budgets: list[dict]) -> list[dict]:
    """Yearly cash figures of the city itself, by economic classification."""
    return [
        {
            "year": b["year"],
            "current_revenues": b["revenues"]["current"]["executed"],
            "capital_expenses": b["expenses"]["capital"]["executed"],
            "capital_grants": b["codes"].get(("revenues", "capital", "320"), 0.0),
            "income_tax": b["codes"][("revenues", "current", "111")],
            "property_tax": b["codes"][("revenues", "current", "121")],
            "fines": b["codes"][("revenues", "current", "222")],
            "loans_received": b["codes"].get(("revenues", "financial", "513"), 0.0),
            "principal_paid": b["codes"].get(("expenses", "financial", "821"), 0.0),
        }
        for b in budgets
    ]


def check_official(official: dict, indiv: list[dict], history: list[dict]) -> None:
    """The figures typed in by hand must agree with the register and the budget portal."""
    by_year = {r["year"]: r for r in indiv}
    budget = {r["year"]: r for r in history}
    for row in official["statutory_debt"]["rows"]:
        year = row["year"]
        debt = row["base"] * row["debt_pct"] / 100
        # Statutory debt = loans in the balance sheet + supplier credits (under 0.7 million)
        rest = debt - by_year[year]["bank_loans"] - by_year[year]["state_loans"]
        if not -20_000 < rest < 700_000:
            raise Rejected(f"official.json: debt ratio {year} does not agree with the balance sheet ({rest:,.0f})")
        if year - 1 in budget and not 0 < row["base"] - budget[year - 1]["current_revenues"] < 5_000_000:
            raise Rejected(f"official.json: current revenues {year - 1} do not agree with the budget portal")
    a = official["account"]
    result = a["current_revenues"] - a["current_expenses"] + a["capital_revenues"] - a["capital_expenses"]
    results = {r["year"]: r["result"] for r in official["budget_result"]["rows"]}
    funded = a["funded_by_loans"] + a["funded_by_reserve"] + a["funded_by_development_fee"]
    if abs(result + a["result_adjustment"] - results[a["year"]]) > 0.05 or abs(funded + results[a["year"]]) > 0.05:
        raise Rejected("official.json: the budget result does not add up")
    portal = budget[a["year"]]["current_revenues"] + a["organisations_revenues"]
    if abs(portal - a["current_revenues"]) > 0.05:
        raise Rejected("official.json: current revenues do not agree with the budget portal")


def main() -> None:
    args = register.arguments(__doc__)
    official = json.loads((FOLDER / "official.json").read_text(encoding="utf-8"))
    indiv, kons = register.city_statements(RUZ_ID, ICO, args.stored)
    budgets = [parse_budget(year, rows) for year, rows in load_egov_years(args.stored).items()]
    history = budget_history(budgets)
    check_official(official, indiv, history)
    # The portal shows the city without its schools, so its current revenues are only a check
    history = [{k: v for k, v in r.items() if k != "current_revenues"} for r in history]
    current = {k: v for k, v in budgets[-1].items() if k != "codes"}
    register.add_debt(indiv, {r["year"]: r["bank_loans"] for r in indiv}, load_population(args.stored))
    register.write_finance(
        FOLDER,
        {
            "individual": indiv,
            "consolidated": kons,
            "limits": [{k: r[k] for k in ("year", "debt_pct", "service_pct")} for r in official["statutory_debt"]["rows"]],
            "history": history,
            "results": official["budget_result"]["rows"],
            "fines": {r["year"]: r["fines"] for r in history},
            "budget": {
                **current,
                "until": date.today().isoformat(),
                "loans_received": history[-1]["loans_received"],
                "principal_paid": history[-1]["principal_paid"],
            },
            "entities": register.entity_rows(ENTITIES, args.stored),
        },
    )


if __name__ == "__main__":
    main()
