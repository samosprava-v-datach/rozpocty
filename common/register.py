"""Statements of cities, companies and organisations from the Register of Financial Statements (RÚZ, MF SR).

The same for every city. Only statements of organisations are processed.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json
from pathlib import Path
import time
import urllib.request

from common.checks import Rejected, check_finance

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
RUZ_RAW = RAW / "ruz"
RUZ_API = "https://www.registeruz.sk/cruz-public/api"

# Official MF SR templates
INDIV_BALANCE = 690
INDIV_PNL = 727
KONS_BALANCE = 684
KONS_PNL = 696
POD_TEMPLATE = 699
MICRO_TEMPLATE = 687  # short statement of the smallest companies (Úč MUJ)
FIRST_YEAR = 2014


def fetch_bytes(url: str, cache_path: Path, stored: bool, timeout: int = 25, immutable: bool = False) -> bytes:
    if stored or (immutable and cache_path.exists()):
        if not cache_path.exists():
            raise Rejected(f"missing cached file: {cache_path}")
        return cache_path.read_bytes()
    req = urllib.request.Request(url, headers={"User-Agent": "samosprava-v-datach"})
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as reply:
                body = reply.read()
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_bytes(body)
            return body
        except Exception as err:
            last_err = err
            time.sleep(0.6 * (attempt + 1))
    raise Rejected(f"failed to fetch {url}: {last_err}") from last_err


def ruz_json(endpoint: str, cache_name: str, stored: bool) -> dict:
    # "uz_" records are refreshed: the register adds audit reports and corrections to them later
    immutable = cache_name.startswith(("sablona_", "uv_"))
    raw = fetch_bytes(f"{RUZ_API}/{endpoint}", RUZ_RAW / f"{cache_name}.json", stored, immutable=immutable)
    return json.loads(raw.decode("utf-8"))


def entity(ruz_id: int, ico: str, stored: bool) -> dict:
    uj = ruz_json(f"uctovna-jednotka?id={ruz_id}", f"uj_{ruz_id}", stored)
    if uj.get("ico") != ico:
        raise Rejected(f"unexpected IČO in RÚZ for {ruz_id}: {uj.get('ico')}")
    return uj


def template(sid: int, stored: bool) -> dict:
    return ruz_json(f"sablona?id={sid}", f"sablona_{sid}", stored)


def parse_amount(value: str | None) -> float:
    if value is None:
        return 0.0
    text = str(value).strip().replace("\u00a0", "").replace(" ", "")
    if not text:
        return 0.0
    return float(text)


def table_row_value(
    table_def: dict,
    table_data: dict,
    *,
    col_idx: int,
    code: str | None = None,
    prefix: str | None = None,
    contains: str | None = None,
) -> float:
    ncols = table_def["pocetDatovychStlpcov"]
    values = table_data["data"]
    for idx, row in enumerate(table_def["riadky"]):
        row_code = (row.get("oznacenie") or "").strip()
        row_text = (row.get("text", {}).get("sk") or "").strip()
        if code is not None and row_code == code:
            return parse_amount(values[idx * ncols + col_idx])
        if prefix is not None and row_text.lower().startswith(prefix.lower()):
            return parse_amount(values[idx * ncols + col_idx])
        if contains is not None and contains.lower() in row_text.lower():
            return parse_amount(values[idx * ncols + col_idx])
    raise Rejected(f"row not found in {table_def['nazov']['sk']}: code={code!r}, prefix={prefix!r}, contains={contains!r}")


def extract_balance(vykaz: dict, sablona: dict, consolidated: bool) -> dict:
    tabs_data = vykaz["obsah"]["tabulky"]
    tabs_def = sablona["tabulky"]
    assets_def, assets_data = tabs_def[0], tabs_data[0]
    liab_def, liab_data = tabs_def[1], tabs_data[1]
    asset_col = 0 if consolidated else 2
    liab_col = 0

    assets_total = table_row_value(assets_def, assets_data, col_idx=asset_col, prefix="SPOLU MAJETOK")
    cash = table_row_value(assets_def, assets_data, col_idx=asset_col, code="B.V.")
    equity = table_row_value(liab_def, liab_data, col_idx=liab_col, code="A.")
    liabilities = table_row_value(liab_def, liab_data, col_idx=liab_col, code="B.")
    loans_and_aid = table_row_value(liab_def, liab_data, col_idx=liab_col, code="B.V.")
    long_term_loans = table_row_value(liab_def, liab_data, col_idx=liab_col, code="B.V.1.")
    short_term_loans = table_row_value(liab_def, liab_data, col_idx=liab_col, contains="Bežné bankové úvery")

    out = {
        "assets": round(assets_total, 2),
        "cash": round(cash, 2),
        "equity": round(equity, 2),
        "liabilities": round(liabilities, 2),
        "bank_loans": round(long_term_loans + short_term_loans, 2),
        "long_term_loans": round(long_term_loans, 2),
        "short_term_loans": round(short_term_loans, 2),
        # Repayable aid from the state
        "state_loans": abs(round(loans_and_aid - long_term_loans - short_term_loans, 2)),
    }
    if not consolidated:
        out["tangible_assets"] = round(table_row_value(assets_def, assets_data, col_idx=asset_col, code="A.II."), 2)
        out["tangible_wip"] = round(table_row_value(assets_def, assets_data, col_idx=asset_col, contains="(042)"), 2)
        out["suppliers_payable"] = round(table_row_value(liab_def, liab_data, col_idx=liab_col, code="B.IV.1."), 2)
        out["deferred_grants"] = round(table_row_value(liab_def, liab_data, col_idx=liab_col, contains="(384)"), 2)
    return out


def extract_pnl(vykaz: dict, sablona: dict) -> dict:
    tabs_data = vykaz["obsah"]["tabulky"]
    tabs_def = sablona["tabulky"]
    exp_def, exp_data = tabs_def[0], tabs_data[0]
    rev_def, rev_data = tabs_def[1], tabs_data[1]
    col = 2

    expenses_total = table_row_value(exp_def, exp_data, col_idx=col, prefix="Účtové skupiny 50 - 58 súčet")
    materials = table_row_value(exp_def, exp_data, col_idx=col, code="50")
    services = table_row_value(exp_def, exp_data, col_idx=col, code="51")
    personnel = table_row_value(exp_def, exp_data, col_idx=col, code="52")
    depreciation = table_row_value(exp_def, exp_data, col_idx=col, code="55")
    asset_depreciation = table_row_value(exp_def, exp_data, col_idx=col, code="551")
    interest_exp = table_row_value(exp_def, exp_data, col_idx=col, code="562")
    transfers_exp = table_row_value(exp_def, exp_data, col_idx=col, code="58")

    revenues_total = table_row_value(rev_def, rev_data, col_idx=col, prefix="Účtová trieda 6 súčet")
    tax_revenues = table_row_value(rev_def, rev_data, col_idx=col, code="632")
    fee_revenues = table_row_value(rev_def, rev_data, col_idx=col, code="633")
    provisions_rev = table_row_value(rev_def, rev_data, col_idx=col, code="65")
    transfers_rev = table_row_value(rev_def, rev_data, col_idx=col, code="69")
    net_result = table_row_value(rev_def, rev_data, col_idx=col, prefix="Výsledok hospodárenia po zdanení")

    other_exp = round(expenses_total - (materials + services + personnel + depreciation + transfers_exp), 2)
    other_rev = round(revenues_total - provisions_rev - (tax_revenues + fee_revenues + transfers_rev), 2)

    return {
        "revenues": round(revenues_total, 2),
        "tax_revenues": round(tax_revenues, 2),
        "fee_revenues": round(fee_revenues, 2),
        "transfers_rev": round(transfers_rev, 2),
        "other_rev": other_rev,
        "expenses": round(expenses_total, 2),
        "materials": round(materials, 2),
        "services": round(services, 2),
        "personnel": round(personnel, 2),
        "depreciation": round(depreciation, 2),
        "asset_depreciation": round(asset_depreciation, 2),
        # Provisions are kept apart: some cities cancel and create them again every year, which
        # adds the same money to revenues and expenses.
        "provisions_exp": round(depreciation - asset_depreciation, 2),
        "provisions_rev": round(provisions_rev, 2),
        "transfers_exp": round(transfers_exp, 2),
        "other_exp": other_exp,
        "interest_exp": round(interest_exp, 2),
        "net_result": round(net_result, 2),
    }


def extract_pod_company(vykaz: dict, sablona: dict) -> dict:
    tabs_data = vykaz["obsah"]["tabulky"]
    tabs_def = sablona["tabulky"]
    assets_def, assets_data = tabs_def[0], tabs_data[0]
    liab_def, liab_data = tabs_def[1], tabs_data[1]
    pnl_def, pnl_data = tabs_def[2], tabs_data[2]

    assets = table_row_value(assets_def, assets_data, col_idx=2, prefix="SPOLU MAJETOK")
    equity = table_row_value(liab_def, liab_data, col_idx=0, code="A.")
    long_loans = table_row_value(liab_def, liab_data, col_idx=0, code="B.III")
    short_loans = table_row_value(liab_def, liab_data, col_idx=0, code="B.VI.")
    revenues = table_row_value(pnl_def, pnl_data, col_idx=0, prefix="Výnosy z hospodárskej činnosti spolu")
    net_result = table_row_value(pnl_def, pnl_data, col_idx=0, prefix="Výsledok hospodárenia za účtovné obdobie po zdanení")

    return {
        "assets": round(assets, 2),
        "equity": round(equity, 2),
        "bank_loans": round(long_loans + short_loans, 2),
        "revenues": round(revenues, 2),
        "net_result": round(net_result, 2),
    }


def extract_micro_company(vykaz: dict, sablona: dict) -> dict:
    assets, liabilities, pnl = zip(sablona["tabulky"], vykaz["obsah"]["tabulky"])
    value = lambda table, **row: table_row_value(*table, col_idx=0, **row)
    return {
        "assets": round(value(assets, prefix="SPOLU MAJETOK"), 2),
        "equity": round(value(liabilities, code="A."), 2),
        "bank_loans": round(value(liabilities, code="B.III.") + value(liabilities, code="B.VI."), 2),
        "revenues": round(value(pnl, prefix="Výnosy z hospodárskej činnosti spolu"), 2),
        "net_result": round(value(pnl, prefix="Výsledok hospodárenia za účtovné obdobie po zdanení"), 2),
    }


def city_statements(ruz_id: int, ico: str, stored: bool) -> tuple[list[dict], list[dict]]:
    """Individual and consolidated statements of a city, the latest filed for every year."""
    uj = entity(ruz_id, ico, stored)
    zids = uj["idUctovnychZavierok"]
    with ThreadPoolExecutor(max_workers=6) as pool:
        zavierky = list(pool.map(lambda zid: ruz_json(f"uctovna-zavierka?id={zid}", f"uz_{zid}", stored), zids))

    latest: dict[tuple[int, bool], dict] = {}
    for z in zavierky:
        year = int(z["obdobieOd"][:4])
        if year < FIRST_YEAR:
            continue
        kons = bool(z.get("konsolidovana"))
        key = (year, kons)
        prev = latest.get(key)
        if prev is None or (z.get("datumPodania", ""), z["id"]) > (prev.get("datumPodania", ""), prev["id"]):
            latest[key] = z

    all_vids = [vid for z in latest.values() for vid in z.get("idUctovnychVykazov", [])]
    with ThreadPoolExecutor(max_workers=6) as pool:
        vykazy_list = list(pool.map(lambda vid: ruz_json(f"uctovny-vykaz?id={vid}", f"uv_{vid}", stored), all_vids))
    vykazy = {v["id"]: v for v in vykazy_list}

    indiv_years: list[dict] = []
    kons_years: list[dict] = []

    for (year, kons), z in sorted(latest.items()):
        bal_sid = KONS_BALANCE if kons else INDIV_BALANCE
        pnl_sid = KONS_PNL if kons else INDIV_PNL
        bal_v = pnl_v = None
        for vid in z.get("idUctovnychVykazov", []):
            v = vykazy[vid]
            if v.get("idSablony") == bal_sid and v.get("obsah", {}).get("tabulky"):
                bal_v = v
            elif v.get("idSablony") == pnl_sid and v.get("obsah", {}).get("tabulky"):
                pnl_v = v
        if not bal_v or not pnl_v:
            raise Rejected(f"missing balance or P&L statement for {year} (kons={kons}, zid={z['id']})")
        record = {
            "year": year,
            "uz_id": z["id"],
            "filed": z.get("datumPodania", ""),
            **extract_balance(bal_v, template(bal_sid, stored), consolidated=kons),
            **extract_pnl(pnl_v, template(pnl_sid, stored)),
        }
        (kons_years if kons else indiv_years).append(record)

    if not indiv_years or not kons_years:
        raise Rejected("no financial statements parsed from RÚZ")
    return indiv_years, kons_years


def entity_rows(entities: list[dict], stored: bool) -> list[dict]:
    """The last individual statement of every company and organisation of a city."""
    results: list[dict] = []
    for ent in entities:
        uid = ent["ruz_id"]
        uj = entity(uid, ent["ico"], stored)
        zids = uj.get("idUctovnychZavierok", [])
        with ThreadPoolExecutor(max_workers=3) as pool:
            zs = list(pool.map(lambda zid: ruz_json(f"uctovna-zavierka?id={zid}", f"uz_{zid}", stored), zids))
        zs = [z for z in zs if not z.get("konsolidovana")]
        zs.sort(key=lambda z: (z.get("obdobieOd", ""), z.get("datumPodania", ""), z["id"]))
        latest = zs[-1]
        year = int(latest["obdobieOd"][:4])

        vids = latest.get("idUctovnychVykazov", [])
        with ThreadPoolExecutor(max_workers=4) as pool:
            vs = list(pool.map(lambda vid: ruz_json(f"uctovny-vykaz?id={vid}", f"uv_{vid}", stored), vids))

        if ent["kind"] == "company":
            # The first statement of a template, as for the organisations below
            by_template = {v.get("idSablony"): v for v in reversed(vs) if v.get("obsah", {}).get("tabulky")}
            if POD_TEMPLATE in by_template:
                metrics = extract_pod_company(by_template[POD_TEMPLATE], template(POD_TEMPLATE, stored))
            elif MICRO_TEMPLATE in by_template:
                metrics = extract_micro_company(by_template[MICRO_TEMPLATE], template(MICRO_TEMPLATE, stored))
            else:
                raise Rejected(f"missing Úč POD or Úč MUJ statement for {ent['name']} ({year})")
        else:
            bal_v = next((v for v in vs if v.get("idSablony") == INDIV_BALANCE and v.get("obsah", {}).get("tabulky")), None)
            pnl_v = next((v for v in vs if v.get("idSablony") == INDIV_PNL and v.get("obsah", {}).get("tabulky")), None)
            if not bal_v or not pnl_v:
                raise Rejected(f"missing ROPO statements for {ent['name']} ({year})")
            bal = extract_balance(bal_v, template(INDIV_BALANCE, stored), consolidated=False)
            pnl = extract_pnl(pnl_v, template(INDIV_PNL, stored))
            metrics = {
                "assets": bal["assets"],
                "equity": bal["equity"],
                "bank_loans": bal["bank_loans"],
                "revenues": pnl["revenues"],
                "net_result": pnl["net_result"],
            }

        results.append(
            {
                "name": ent["name"],
                "ico": ent["ico"],
                "ruz_id": uid,
                "role": ent["role"],
                "kind": ent["kind"],
                "year": year,
                "filed": latest.get("datumPodania", ""),
                **metrics,
            }
        )
    return sort_entities(results)


def sort_entities(rows: list[dict]) -> list[dict]:
    """Companies first, the largest first."""
    return sorted(rows, key=lambda x: (0 if x["kind"] == "company" else 1, -x["revenues"]))


def add_debt(rows: list[dict], debts: dict[int, float], residents: dict[int, int]) -> None:
    """The debt that the page shows, per resident and its yearly change."""
    previous = None
    for row in rows:
        row["debt"] = debts[row["year"]]
        row["residents"] = residents.get(row["year"])
        row["debt_per_capita"] = round(row["debt"] / row["residents"], 2) if row["residents"] else None
        row["debt_change"] = round(row["debt"] - previous["debt"], 2) if previous else None
        previous = row


def arguments(description: str) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--stored", action="store_true", help="Read cached raw files in data/raw/ without downloading.")
    return parser.parse_args()


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {path.relative_to(ROOT)}")


def write_finance(folder: Path, finance: dict) -> None:
    """Write finance.json of a city. When a check fails, the last valid file stays."""
    check_finance(finance)
    write_json(folder / "finance.json", {"updated": date.today().isoformat(), **finance})
