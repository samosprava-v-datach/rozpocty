"""Compare the debt of the regional capitals and load the price index. Writes data/comparison.json."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json

from common import register
from common.checks import Rejected

PRICES_URL = (
    "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_ainr"
    "?geo=SK&sinceTimePeriod=2014&coicop18=TOTAL&unit=INX_A_AVG"
)

# boroughs: they keep separate accounts, so the debt and revenues of the whole city are higher
CITIES = [
    {"slug": "bratislava", "ico": "00603481", "ruz_id": 10882, "name": "Bratislava", "boroughs": True},
    {"slug": "kosice", "ico": "00691135", "ruz_id": 25709, "name": "Košice", "boroughs": True},
    {"slug": "trnava", "ico": "00313114", "ruz_id": 5170, "name": "Trnava"},
    {"slug": "nitra", "ico": "00308307", "ruz_id": 27830, "name": "Nitra"},
    {"slug": "trencin", "ico": "00312037", "ruz_id": 25694, "name": "Trenčín"},
    {"slug": "zilina", "ico": "00321796", "ruz_id": 6534, "name": "Žilina"},
    {"slug": "banska-bystrica", "ico": "00313271", "ruz_id": 28450, "name": "Banská Bystrica"},
    {"slug": "presov", "ico": "00327646", "ruz_id": 2217, "name": "Prešov"},
]


def load_prices(stored: bool) -> dict[int, float]:
    data = json.loads(register.fetch_bytes(PRICES_URL, register.RAW / "prices.json", stored))
    years = data["dimension"]["time"]["category"]["index"]
    if data["dimension"]["unit"]["category"]["index"] != {"INX_A_AVG": 0}:
        raise Rejected("Eurostat price index has an unexpected unit")
    return {int(year): data["value"][str(i)] for year, i in years.items() if str(i) in data["value"]}


def load_cities(stored: bool) -> dict:
    """Debt and revenues in the last year that all of the cities have filed."""
    statements: dict[str, dict[int, dict]] = {}
    for city in CITIES:
        uj = register.entity(city["ruz_id"], city["ico"], stored)
        with ThreadPoolExecutor(max_workers=4) as pool:
            zs = list(pool.map(lambda zid: register.ruz_json(f"uctovna-zavierka?id={zid}", f"uz_{zid}", stored), uj["idUctovnychZavierok"]))
        zs = [z for z in zs if not z.get("konsolidovana")]
        zs.sort(key=lambda z: (z.get("datumPodania", ""), z["id"]))
        statements[city["slug"]] = {int(z["obdobieOd"][:4]): z for z in zs}
    year = min(max(by_year) for by_year in statements.values())

    rows = []
    for city in CITIES:
        filed = statements[city["slug"]][year]
        vs = [register.ruz_json(f"uctovny-vykaz?id={vid}", f"uv_{vid}", stored) for vid in filed["idUctovnychVykazov"]]
        by_template = {v["idSablony"]: v for v in vs if v.get("obsah", {}).get("tabulky")}
        if not {register.INDIV_BALANCE, register.INDIV_PNL} <= by_template.keys():
            raise Rejected(f"missing statements for {city['name']} ({year})")
        balance = register.extract_balance(
            by_template[register.INDIV_BALANCE], register.template(register.INDIV_BALANCE, stored), consolidated=False
        )
        pnl = register.extract_pnl(by_template[register.INDIV_PNL], register.template(register.INDIV_PNL, stored))
        debt = round(balance["bank_loans"] + balance["state_loans"], 2)
        revenues = round(pnl["revenues"] - pnl["provisions_rev"], 2)
        rows.append(
            {
                "slug": city["slug"],
                "name": city["name"],
                "boroughs": city.get("boroughs", False),
                "debt": debt,
                "cash": balance["cash"],
                "revenues": revenues,
                "debt_pct": round(debt / revenues * 100, 1),
            }
        )
    return {"year": year, "cities": sorted(rows, key=lambda r: -r["debt_pct"])}


def add_legal_debt(peers: dict, legal: dict) -> None:
    """The debt ratio by law, typed in from a PDF. Left out when it is from another year than the statements."""
    if legal["year"] != peers["year"]:
        return
    if legal["pct"].keys() != {c["slug"] for c in peers["cities"]}:
        raise Rejected("data/official.json: legal_debt does not have the same cities")
    for city in peers["cities"]:
        city["legal_pct"] = legal["pct"][city["slug"]]
    peers["legal_source"] = {k: legal[k] for k in ("title", "url", "place")}


def main() -> None:
    args = register.arguments(__doc__)
    peers = load_cities(args.stored)
    add_legal_debt(peers, json.loads((register.ROOT / "data" / "official.json").read_text(encoding="utf-8"))["legal_debt"])
    prices = load_prices(args.stored)
    register.write_json(
        register.ROOT / "data" / "comparison.json", {"updated": date.today().isoformat(), "prices": prices, "peers": peers}
    )


if __name__ == "__main__":
    main()
