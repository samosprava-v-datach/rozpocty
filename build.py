"""Write the page of every city and the overview to site/."""

from datetime import date
from html import escape
from importlib import import_module
import json
from pathlib import Path
import re

from common.charts import (
    bar_label, breakdown_bars, budget_list, columns, day, eur, eur_k, eur_m, fmt_pct, key, paragraphs, signed_num, table,
)
from common.city import City, context
from common.texts import PRIVACY, RUZ_ENTITY_URL, defaults

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "site"
HOME = "https://samosprava-v-datach.github.io/"
ISSUES = "https://github.com/samosprava-v-datach/rozpocty/issues/new?template=chyba.yml"
CONTACT = "samosprava.data.opravy@gmail.com"
TOPICS = [
    (f"{HOME}municipal-tracker/", "Hlasovania v mestách a krajoch"),
    (f"{HOME}byvanie/", "Byty a obyvatelia miest"),
    (HOME, "Všetky témy"),
]
# Pages of our other sites about one city, by its slug
HOUSING = {"banska-bystrica", "bratislava", "kosice", "nitra", "presov", "trencin", "trnava", "zilina"}
SPENDING = {"bratislava", "trnava"}


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def city_modules() -> dict:
    """Every folder in cities/ that has a page. A folder is a Python package, so it has _ instead of -."""
    return {path.parent: import_module(f"cities.{path.parent.name}.page") for path in sorted((ROOT / "cities").glob("*/page.py"))}


def footer_links(city: City | None = None) -> str:
    """Links by group. The footer names topics and never lists cities, so it stays as long as it is when a city is added."""
    groups = [("Ďalšie témy", TOPICS)]
    if city:
        about = [(f"{HOME}byvanie/{city.slug}/", "Byty a obyvatelia", HOUSING), (f"{HOME}{city.slug}-crzp/", "Výdavky mesta", SPENDING)]
        groups.insert(0, ("Rozpočty a dlhy", [("../", "Všetky mestá")]))
        if own := [(url, name) for url, name, slugs in about if city.slug in slugs]:
            groups.insert(0, (f"{city.name}: ďalšie údaje", own))
    return "<nav class=\"foot-links\" aria-label=\"Ďalšie stránky\">" + "".join(
        f"<div><b>{heading}</b><ul>" + "".join(f"<li><a href=\"{url}\">{name}</a></li>" for url, name in links) + "</ul></div>"
        for heading, links in groups
    ) + "</nav>"


def frame(title: str, description: str, body: str, sources: str, root: str, owner: str = "mesta", city: City | None = None) -> str:
    """Head, header and footer. root is the way from the page to site/."""
    return f"""<!doctype html>
<html lang="sk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="icon" href="{root}logo/favicon.svg">
<link rel="stylesheet" href="{root}samosprava.css">
<link rel="stylesheet" href="{root}style.css">
<script src="{root}theme.js"></script>
<script src="{root}report.js" defer></script>
</head>
<body>
<a class="skip" href="#obsah">Preskočiť na obsah</a>
<header class="site-head"><div class="wrap"><img src="{root}logo/logo.svg" alt=""><b><a href="{HOME}">Samospráva v dátach</a></b><span class="name">{title}</span><small>neoficiálny projekt</small><a class="src" href="#zdroje">Odkiaľ sú údaje</a><a class="report" href="{ISSUES}" target="_blank" rel="noopener">Nahlásiť chybu</a></div></header>

<main id="obsah">
{body}
</main>

<footer class="site-foot" id="zdroje"><div class="wrap">
<b>Samospráva v dátach</b>
<p class="note">Toto nie je oficiálna stránka {owner}. Zdroje: {sources}</p>
{footer_links(city)}
<p>Našli ste chybu? Napíšte na <a href="mailto:{CONTACT}">{CONTACT}</a>.</p>
</div></footer>
</body>
</html>
"""


def peer_bars(peers: list[dict], own: str, pages: dict[str, str]) -> str:
    """Debt of the cities as a share of their revenues. pages: slug and link of cities with a page."""
    link = peer_link(pages)
    top = peers[0]["debt_pct"]
    return "<ul class=\"bars\">" + "".join(
        f"<li><span>{link(c)}<span class=\"sub\">na účtoch {eur_m(c['cash'], 1)}</span></span>"
        f"<span class=\"track\"><i class=\"{'a' if c['slug'] == own else 'b'}\" style=\"width:{c['debt_pct'] / top * 100:.1f}%\"></i></span>"
        f"<b>{fmt_pct(c['debt_pct'], 1)}<span class=\"sub\">{eur_m(c['debt'], 1)}</span></b></li>"
        for c in peers
    ) + "</ul>"


def peer_link(pages: dict[str, str]):
    return lambda c: f"<a href=\"{pages[c['slug']]}\">{escape(c['name'])}</a>" if c["slug"] in pages else escape(c["name"])


def legal_bars(peers: list[dict], pages: dict[str, str]) -> str:
    """Two bars for every city on one scale: debt as a share of revenues and the ratio by law."""
    top = max(max(c["debt_pct"], c["legal_pct"]) for c in peers)
    link = peer_link(pages)
    return key(("a", "dlh k ročným výnosom"), ("b", "ukazovateľ podľa zákona")) + "<ul class=\"bars\">" + "".join(
        f"<li><span>{link(c)}<span class=\"sub\">dlh {eur_m(c['debt'], 1)}, na účtoch {eur_m(c['cash'], 1)}</span></span>"
        f"<span class=\"track two\"><i class=\"a\" style=\"width:{c['debt_pct'] / top * 100:.1f}%\"></i>"
        f"<i class=\"b\" style=\"width:{c['legal_pct'] / top * 100:.1f}%\"></i></span>"
        f"<b>{fmt_pct(c['debt_pct'], 1)}<span class=\"sub\">podľa zákona {fmt_pct(c['legal_pct'], 1)}</span></b></li>"
        for c in peers
    ) + "</ul>"


def optional_table(rows: list[dict], names: list[tuple[str, str]], cell=eur) -> str:
    """A table by year, the newest first, with the columns that the city has."""
    names = [(k, name) for k, name in names if any(r.get(k) is not None for r in rows)]
    return table(
        ["Rok", *(name for _, name in names)],
        [[str(r["year"]), *("chýba" if r.get(k) is None else cell(r[k]) for k, _ in names)] for r in reversed(rows)],
    )


def yearly(rows: list[dict], label: str, part, val, title, low: bool = True, **options) -> str:
    return columns([{"year": r["year"], "val": val(r), "title": title(r), "parts": part(r)} for r in rows], label, low=low, **options)


def pair(a: str, b: str):
    """Two columns next to each other."""
    return lambda r: [("a half", 0.0, r[a]), ("b half right", 0.0, r[b])]


def gain(field: str):
    return lambda r: [("pos" if r[field] >= 0 else "neg", min(r[field], 0.0), max(r[field], 0.0))]


def section(heading: str, *parts: str) -> str:
    return f"<section>\n<h2>{heading}</h2>\n" + "\n".join(p for p in parts if p) + "\n</section>\n"


def split(*halves: tuple[str, str]) -> str:
    return "<div class=\"split\">" + "".join(f"<div><h3>{heading}</h3>{html}</div>" for heading, html in halves) + "</div>"


def scroll_table(head: list[str], rows: str) -> str:
    return (
        "<div class=\"scroll\"><table class=\"numbers\"><thead><tr>" + "".join(f"<th>{h}</th>" for h in head)
        + f"</tr></thead><tbody>{rows}</tbody></table></div>"
    )


def debt_section(c, t: dict, pages: dict[str, str]) -> str:
    city = c.city
    million = lambda field, signed=False: lambda r: bar_label(r[field], city.decimals, signed)
    period = f"v rokoch {c.first['year']} až {c.last['year']}"
    ratio = {r["year"]: r["debt_pct"] for r in c.limits}
    debt_chart = yearly(
        c.indiv,
        f"Dlh a peniaze na bankových účtoch mesta {city.name} {period}.",
        pair("debt", "cash"),
        million("debt"),
        lambda r: (
            f"{r['year']}: dlh {eur_m(r['debt'], 1)} ({eur(r['debt_per_capita'])} na obyvateľa), "
            f"peniaze na účtoch {eur_m(r['cash'], 1)}"
        ),
        low=False,
    )
    ratio_chart = yearly(
        c.limits,
        f"Zákonný ukazovateľ dlhu {city.genitive} v rokoch {c.limits[0]['year']} až {c.legal['year']} voči hraniciam 50 % a 60 %.",
        lambda r: [("a", 0.0, r["debt_pct"])],
        lambda r: f"{r['debt_pct']:.0f} %",
        lambda r: (
            f"{r['year']}: dlh {fmt_pct(r['debt_pct'], 2)} bežných príjmov predchádzajúceho roka"
            + (f", splátky {fmt_pct(r['service_pct'], 2)}" if "service_pct" in r else "")
        ),
        max_override=70.0,
        limits=((50.0, "50 %: povinné opatrenia"), (60.0, "60 %: zákonný strop")),
    )
    spent = [{**r, "spent": c.history_by_year[r["year"]]["capital_expenses"]} for r in c.indiv[1:]]
    invest_chart = yearly(
        spent,
        f"Kapitálové výdavky {city.genitive} a ročná zmena dlhu v rokoch {spent[0]['year']} až {c.last['year']}.",
        lambda r: [("a half", 0.0, r["spent"]), ("b half right", min(r["debt_change"], 0.0), max(r["debt_change"], 0.0))],
        million("spent"),
        lambda r: (
            f"{r['year']}: kapitálové výdavky {eur_m(r['spent'], 1)}, zmena dlhu {eur_m(r['debt_change'], 1, signed=True)}, "
            f"rozostavaný majetok (042) {eur_m(r['tangible_wip'], 1)}"
        ),
    )
    debt_table = table(
        ["Rok", "Dlh", "Zákonný ukazovateľ", "Dlh na obyvateľa", "Peniaze na účtoch", "Rozostavané (042)", "Úroky"],
        [
            [
                str(r["year"]),
                eur(r["debt"]),
                fmt_pct(ratio[r["year"]], 2) if r["year"] in ratio else "chýba",
                *(eur(r[k]) for k in ("debt_per_capita", "cash", "tangible_wip", "interest_exp")),
            ]
            for r in reversed(c.indiv)
        ],
    )
    result = ""
    if c.results:
        result = "\n".join(
            [
                "<h3>Prebytok alebo schodok rozpočtu (mil. €)</h3>",
                paragraphs(t["result_text"]),
                key(("pos", "prebytok"), ("neg", "schodok")),
                yearly(
                    c.results,
                    f"Prebytok alebo schodok rozpočtu {city.genitive} v rokoch {c.results[0]['year']} až {c.results[-1]['year']}.",
                    gain("result"),
                    million("result", True),
                    lambda r: (
                        f"{r['year']}: výsledok rozpočtu {eur_m(r['result'], 1, signed=True)}"
                        + (f", z toho bežný rozpočet {eur_m(r['current'], 1, signed=True)}" if "current" in r else "")
                    ),
                ),
                optional_table(
                    c.results,
                    [("current", "Bežný rozpočet"), ("capital", "Kapitálový rozpočet"), ("result", "Výsledok rozpočtu")],
                    signed_num,
                ),
                paragraphs(t["result_note"], "note"),
            ]
        )
    return section(
        "Dlh, limity a investície",
        paragraphs(t["debt_text"]),
        key(("a", "dlh (čísla nad stĺpcami v mil. €)"), ("b", "peniaze na bankových účtoch")),
        debt_chart,
        paragraphs(t["debt_note"], "note"),
        "<h3>Ako blízko je mesto k zákonným limitom</h3>",
        paragraphs(t["limits_text"]),
        ratio_chart,
        paragraphs(t["limits_note"], "note"),
        f"<h3>{city.name} a ostatné krajské mestá ({c.peers_year})</h3>",
        paragraphs(t["peers_text"]),
        peer_bars(c.peers, city.slug, pages),
        paragraphs(t["peers_note"], "note"),
        "<h3>Investície a zmena dlhu</h3>",
        paragraphs(t["invest_text"]),
        key(("a", "kapitálové výdavky (čísla nad stĺpcami v mil. €)"), ("b", "zmena dlhu za rok")),
        invest_chart,
        debt_table,
        result,
    )


def accounts_section(c, t: dict) -> str:
    city = c.city
    period = f"v rokoch {c.first['year']} až {c.last['year']}"
    rows = [
        {
            **r,
            "kons_revenues": None if city.without_provisions else c.kons_by_year[r["year"]]["revenues"],
            "kons_result": c.kons_by_year[r["year"]]["net_result"],
            "shown_provisions_rev": r["provisions_rev"] if city.without_provisions else None,
            "shown_provisions_exp": r["provisions_exp"] if city.without_provisions else None,
        }
        for r in c.indiv
    ]
    plain = [
        ("rev_net", "Výnosy"),
        ("exp_net", "Náklady"),
        ("shown_provisions_rev", "Rezervy a opravné položky vo výnosoch"),
        ("shown_provisions_exp", "V nákladoch"),
        ("net_result", "Výsledok mesta"),
        ("kons_revenues", "Konsolidované výnosy"),
        ("kons_result", "Konsolidovaný výsledok"),
    ]
    plain = [(k, name) for k, name in plain if rows[0][k] is not None]
    accounts_table = table(
        ["Rok", *(name for _, name in plain)],
        [[str(r["year"]), *(signed_num(r[k]) if k.endswith("result") else eur(r[k]) for k, _ in plain)] for r in reversed(rows)],
    )
    return section(
        "Výnosy, náklady a výsledok hospodárenia",
        paragraphs(t["accounts_text"]),
        key(("a", "výnosy mesta (čísla nad stĺpcami v mil. €)"), ("b", "náklady mesta")),
        yearly(
            c.indiv,
            f"Výnosy a náklady mesta {city.name} {period}.",
            pair("rev_net", "exp_net"),
            lambda r: bar_label(r["rev_net"], city.decimals),
            lambda r: f"{r['year']}: výnosy {eur_m(r['rev_net'], 1)}, náklady {eur_m(r['exp_net'], 1)}",
            low=False,
        ),
        paragraphs(t["provisions_note"], "note"),
        "<h3>Výsledok hospodárenia po zdanení (mil. €)</h3>",
        key(("pos", "zisk"), ("neg", "strata")),
        yearly(
            c.indiv,
            f"Výsledok hospodárenia mesta {city.name} po zdanení {period}.",
            gain("net_result"),
            lambda r: bar_label(r["net_result"], city.decimals, True),
            lambda r: f"{r['year']}: výsledok hospodárenia po zdanení {eur_m(r['net_result'], 1, signed=True)}",
        ),
        paragraphs(t["net_note"], "note"),
        accounts_table,
    )


def sources_section(c, t: dict) -> str:
    last, history = c.last, c.history
    items = lambda names: sorted(((name, last[k], sub) for k, (name, sub) in names.items()), key=lambda x: -x[1])
    return section(
        f"Odkiaľ má mesto peniaze a na čo ich míňa ({last['year']})",
        paragraphs(t["sources_text"]),
        split(
            (f"Výnosy mesta ({eur_m(last['rev_net'], 1)})", breakdown_bars(items(t["revenues"]), last["rev_net"], "a")),
            (f"Náklady mesta ({eur_m(last['exp_net'], 1)})", breakdown_bars(items(t["expenses"]), last["exp_net"], "b")),
        ),
        "<h3>Dve najväčšie dane</h3>",
        paragraphs(t["taxes_text"]),
        key(("a", "podiel na dani z príjmov (čísla nad stĺpcami v mil. €)"), ("b", "daň z nehnuteľností")),
        yearly(
            history,
            f"Podiel na dani z príjmov a daň z nehnuteľností mesta {c.city.name} v rokoch {history[0]['year']} až {history[-1]['year']}.",
            pair("income_tax", "property_tax"),
            lambda r: bar_label(r["income_tax"], c.city.decimals),
            lambda r: f"{r['year']}: podiel na dani z príjmov {eur_m(r['income_tax'], 1)}, daň z nehnuteľností {eur_m(r['property_tax'], 1)}",
        ),
        optional_table(
            history,
            [
                ("income_tax", "Podiel na dani z príjmov"),
                ("property_tax", "Daň z nehnuteľností"),
                ("current_revenues", "Bežné príjmy"),
                ("current_expenses", "Bežné výdavky"),
                ("capital_grants", "Kapitálové granty"),
                ("capital_expenses", "Kapitálové výdavky"),
            ],
        ),
        paragraphs(t["taxes_note"], "note"),
    )


def budget_section(c, t: dict) -> str:
    if not c.budget:
        return ""
    budget, year = c.budget, c.budget["year"]
    top = max(p["executed"] for p in budget["programs"]) or 1.0
    programs = "<ul class=\"bars\">" + "".join(
        f"<li><span>{escape(p['name'])}"
        f"<span class=\"sub\">schválené {eur_m(p['approved'], 1)}, po úprave {eur_m(p['amended'], 1)}, vyčerpané na {fmt_pct(p['pct'], 1)}</span></span>"
        f"<span class=\"track\"><i class=\"a\" style=\"width:{p['executed'] / top * 100:.1f}%\"></i></span>"
        f"<b>{eur_m(p['executed'], 1)}<span class=\"sub\">investície {eur_m(p['capital']['executed'], 1)}</span></b></li>"
        for p in budget["programs"]
    ) + "</ul>"
    items = "".join(
        f"<tr><th scope=\"row\">{escape(s['name'])}</th>"
        + "".join(f"<td>{eur_m(s[k], 2)}</td>" for k in ("approved", "amended", "executed"))
        + f"<td>{fmt_pct(s['pct'], 1)}</td></tr>"
        for s in budget["capital_items"][:8]
    )
    return section(
        f"Plnenie rozpočtu po programoch ({year})",
        paragraphs(t["budget_text"]),
        split(
            (
                f"Príjmy rozpočtu {year}",
                budget_list(
                    budget["revenues"],
                    [
                        ("current", "Bežné príjmy"),
                        ("capital", "Kapitálové príjmy"),
                        ("financial", "Príjmové finančné operácie"),
                        ("total", t["budget_revenue_total"]),
                    ],
                ),
            ),
            (
                f"Výdavky rozpočtu {year}",
                budget_list(
                    budget["expenses"],
                    [
                        ("current", "Bežné výdavky"),
                        ("capital", "Kapitálové výdavky"),
                        ("financial", "Výdavkové finančné operácie"),
                        ("total", t["budget_total"]),
                    ],
                ),
            ),
        ),
        f"<h3>Výdavky podľa mestských programov ({year})</h3>",
        paragraphs(t["programs_text"]),
        programs,
        f"<h3>Kde mesto investuje ({year})</h3>",
        paragraphs(t["items_text"]),
        scroll_table([c.city.items_name, "Schválené", "Po úprave", "Minuté", "Minuté v %"], items),
        paragraphs(t["budget_note"], "note"),
    )


def watch_section(c, t: dict) -> str:
    city = c.city
    cards = "".join(f"<div class=\"mini-card\"><dt>{name}</dt><dd>{value}</dd><p>{text}</p></div>" for name, value, text in t["cards"])
    personnel = yearly(
        c.indiv,
        f"Osobné náklady mesta {city.name} v rokoch {c.first['year']} až {c.last['year']} v mil. €.",
        lambda r: [("a", 0.0, r["personnel"])],
        lambda r: bar_label(r["personnel"], city.decimals),
        lambda r: f"{r['year']}: osobné náklady {eur_m(r['personnel'], 1)}",
    )
    charts = [("Osobné náklady mesta (mil. €)", personnel)]
    if c.fines:
        unit = "tis. €" if city.fines_in_thousands else "mil. €"
        fines = [{"year": year, "fines": value} for year, value in sorted(c.fines.items())]
        charts.append(
            (
                f"{city.fines_name} ({unit})",
                yearly(
                    fines,
                    f"{city.fines_name}, {city.name}, v rokoch {fines[0]['year']} až {fines[-1]['year']} v {unit}",
                    lambda r: [("b", 0.0, r["fines"])],
                    lambda r: f"{round(r['fines'] / 1e3)}" if city.fines_in_thousands else bar_label(r["fines"], 1),
                    lambda r: f"{r['year']}: {city.fines_name.lower()} {eur_k(r['fines'])}",
                ),
            )
        )
    return section(
        t["watch_heading"],
        paragraphs(t["watch_text"]),
        f"<dl class=\"mini-grid\">{cards}</dl>",
        paragraphs(t["watch_note"], "note"),
        split(*charts),
        optional_table(
            [{**r, "fines": c.fines.get(r["year"])} for r in c.indiv],
            [
                ("personnel", "Osobné náklady (52)"),
                ("fines", city.fines_name),
                ("suppliers_payable", "Záväzky voči dodávateľom (321)"),
                ("deferred_grants", "Výnosy budúcich období (384)"),
            ],
        ),
    )


GROUP_NAMES = {
    "bank_loans": ("Bankové úvery mesta", "Konsolidované bankové úvery"),
    "assets": ("Majetok mesta", "Konsolidovaný majetok"),
    "revenues": ("Výnosy mesta", "Konsolidované výnosy"),
    "cash": ("Peniaze na účtoch mesta", "Konsolidované peniaze na účtoch"),
}


def companies_section(c, t: dict) -> str:
    entities = "".join(
        f"<tr><th scope=\"row\"><a href=\"{RUZ_ENTITY_URL.format(e['ruz_id'])}\" target=\"_blank\" rel=\"noopener\">{escape(e['name'])}</a>"
        f"<span class=\"entity-meta\">{escape(e['role'])} · IČO {e['ico']}</span></th>"
        f"<td>{eur_m(e['revenues'], 2)}</td>"
        f"<td class=\"{'neg-num' if e['net_result'] < 0 else 'pos-num'}\">{eur_k(e['net_result'], signed=True)}</td>"
        f"<td>{eur_m(e['bank_loans'], 2) if e['bank_loans'] >= 5000 else eur(e['bank_loans'])}</td>"
        f"<td>{eur_m(e['assets'], 2)}</td></tr>"
        for e in c.entities
    )
    shown = c.city.group_columns
    group = "".join(
        f"<tr><th scope=\"row\">{r['year']}</th>"
        + "".join(f"<td>{eur_m(r[k], 1)}</td><td>{eur_m(c.kons_by_year[r['year']][k], 1)}</td>" for k in shown)
        + "</tr>"
        for r in reversed(c.indiv[-5:])
    )
    head = [f"Organizácia alebo firma ({c.last['year']})", "Výnosy", "Výsledok", "Bankové úvery", "Majetok"]
    return section(
        "Mestské firmy a organizácie",
        paragraphs(t["companies_text"]),
        scroll_table(head, entities) if c.entities else "",
        "<h3>Mesto spolu so školami, organizáciami a firmami</h3>",
        paragraphs(t["group_text"]),
        scroll_table(["Rok", *(name for k in shown for name in GROUP_NAMES[k])], group),
        paragraphs(t["group_note"], "note"),
    )


def out_of(html: str) -> str:
    """Slovak "z" is "zo" before a number read with s or š first: 4, 6, 7, 14, 16, 17, 40 to 49, 60 to 79, 100 to 199, 400..."""
    return re.sub(
        r"\bzo? (?=(\d+))",
        lambda m: "zo " if re.fullmatch(r"[467]|1[467]|[467]\d{1,2}|1\d\d", m[1]) else "z ",
        html,
    )


def render_city(city: City, finance: dict, official: dict, comparison: dict, texts, names: dict[str, str]) -> str:
    """names: slug and genitive of every city that has a page."""
    c = context(city, finance, official, comparison)
    t = defaults(c)
    own = texts(c)
    if unknown := own.keys() - t.keys():
        raise ValueError(f"unknown texts of {city.slug}: {sorted(unknown)}")
    t |= own
    others = {slug: f"../{slug}/" for slug in names if slug != city.slug}
    figures = "".join(f"<div><dt>{name}</dt><dd>{value}</dd></div>" for name, value in t["figures"])
    method = "".join(f"<li>{item}</li>" for item in [*t["method"], PRIVACY])
    body = "\n".join(
        [
            f"<div class=\"wrap intro\">\n<h1>{t['headline']}</h1>",
            paragraphs(t["lead"], "lead"),
            f"<dl class=\"figures\">{figures}</dl>",
            paragraphs(t["intro_note"], "note"),
            "</div>\n",
            debt_section(c, t, others),
            accounts_section(c, t),
            sources_section(c, t),
            budget_section(c, t),
            watch_section(c, t),
            companies_section(c, t),
            f"<section id=\"metodika\" class=\"text\">\n<h2>Ako údaje čítať</h2>\n<ul>{method}</ul>\n</section>",
        ]
    )
    body = out_of(body)
    return frame(f"Rozpočet a dlh {city.genitive}", t["description"], body, f"{t['sources']}. Stiahnuté {day(c.updated)}.", "../", city=city)


def render_overview(comparison: dict, cities: list[tuple[City, dict]]) -> str:
    peers, year = comparison["peers"]["cities"], comparison["peers"]["year"]
    top, low = peers[0], peers[-1]
    pages = {city.slug: f"{city.slug}/" for city, _ in cities}
    figures = "".join(
        f"<div><dt><a href=\"{city.slug}/\">Rozpočet a dlh {city.genitive}</a>: dlh na konci roka {last['year']} "
        f"({eur(last['debt_per_capita'])} na obyvateľa)</dt><dd>{eur_m(last['debt'], 1)}</dd></div>"
        for city, last in ((city, finance["individual"][-1]) for city, finance in cities)
    )
    legal = comparison["peers"].get("legal_source")
    legal_cell = lambda c: f"<td>{fmt_pct(c['legal_pct'], 1)}</td>" if legal else ""
    rows = "".join(
        f"<tr><th scope=\"row\">{escape(c['name'])}</th><td>{eur(c['debt'])}</td><td>{eur(c['revenues'])}</td>"
        f"<td>{fmt_pct(c['debt_pct'], 1)}</td>{legal_cell(c)}<td>{eur(c['cash'])}</td></tr>"
        for c in peers
    )
    head = ["Mesto", "Dlh", "Výnosy", "Dlh k výnosom", *(["Ukazovateľ podľa zákona"] if legal else []), "Peniaze na účtoch"]
    legal_note = (
        f"<p class=\"note\">Ukazovateľ podľa zákona porovnáva dlh s bežnými príjmami predchádzajúceho roka, do ktorých patria aj štátne "
        f"peniaze na školy. Zákon dovoľuje najviac 60 %. Mestá sú v grafe zoradené podľa dlhu k výnosom, podľa zákonného ukazovateľa by bolo ich poradie iné. "
        f"Zdroj: <a href=\"{escape(legal['url'])}\" target=\"_blank\" rel=\"noopener\">{escape(legal['title'])}</a> ({legal['place']}).</p>"
        if legal
        else ""
    )
    body = f"""<div class="wrap intro">
<h1>Koľko dlhujú krajské mestá</h1>
<p class="lead">Najviac v pomere k svojim výnosom dlhuje {top["name"]} (<strong>{fmt_pct(top["debt_pct"], 1)}</strong> ročných výnosov), najmenej {low["name"]} (<strong>{fmt_pct(low["debt_pct"], 1)}</strong>). Odkazy pri sumách vedú na podrobnú stránku každého mesta.</p>
<dl class="figures">{figures}</dl>
</div>

<section>
<h2>Dlh miest v pomere k ich výnosom ({year})</h2>
{legal_bars(peers, pages) if legal else peer_bars(peers, "", pages)}
<p class="note">Dlh sú bankové úvery a pôžičky od štátu na konci roka {year}. Porovnávame ho s výnosmi mesta za celý rok, bez rezerv a opravných položiek.{"" if legal else " Nie je to ukazovateľ podľa zákona."} Bratislava a Košice odovzdávajú časť daní mestským častiam, ktorých výnosy ani dlhy v grafe nie sú, preto sa s ostatnými mestami dajú porovnať iba približne. Sumy v úvode a na stránkach miest sa môžu od grafu líšiť, lebo je to dlh podľa zákona. Najväčší rozdiel majú Košice, do ktorých dlhu patrí aj úver na opravu ciest, ktorý v súvahe nie je medzi bankovými úvermi.</p>
{legal_note}
{scroll_table(head, rows)}
</section>

<section id="metodika" class="text">
<h2>Súkromie</h2>
<p>{PRIVACY}</p>
</section>"""
    updated = day(date.fromisoformat(comparison["updated"]))
    return frame(
        "Rozpočty a dlhy miest",
        "Koľko dlhujú krajské mestá v pomere k svojim výnosom a ako hospodária. Z účtovných závierok miest.",
        body,
        f"<a href=\"https://www.registeruz.sk/\">Register účtovných závierok MF SR</a>. Stiahnuté {updated}.",
        "",
        "miest",
    )


def main() -> None:
    comparison = load(ROOT / "data" / "comparison.json")
    modules = city_modules()
    names = {module.CITY.slug: module.CITY.genitive for module in modules.values()}
    cities = []
    for folder, module in modules.items():
        slug = module.CITY.slug
        finance = load(folder / "finance.json")
        html = render_city(module.CITY, finance, load(folder / "official.json"), comparison, module.texts, names)
        (SITE / slug).mkdir(exist_ok=True)
        (SITE / slug / "index.html").write_text(html, encoding="utf-8", newline="\n")
        cities.append((module.CITY, finance))
    (SITE / "index.html").write_text(render_overview(comparison, cities), encoding="utf-8", newline="\n")
    print(f"Wrote site/index.html and the pages of {', '.join(names)}")


if __name__ == "__main__":
    main()
