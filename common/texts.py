"""Texts that are true for any city. A city replaces or adds its own in cities/<city>/page.py.

Every text is HTML. A value can be a list of paragraphs, and an empty one leaves the paragraph out.
"""

from html import escape
from types import SimpleNamespace

from common.charts import day, eur, eur_m, fmt_pct, pct

RUZ_ENTITY_URL = "https://www.registeruz.sk/cruz-public/domain/accountingentity/show/{}"
PRIVACY = (
    "<strong>Súkromie a GDPR.</strong> Na stránke sú len finančné výkazy právnických osôb (mesta, jeho organizácií a firiem, "
    "ako aj ďalších krajských miest) a súhrnné počty obyvateľov. Osobné údaje fyzických osôb tu nie sú. Stránka nepoužíva cookies. "
    "Návštevnosť meriame nástrojom GoatCounter, ktorý nesleduje jednotlivé osoby. Stránka beží na platforme GitHub Pages, ktorá spracúva "
    "IP adresy návštevníkov."
)
REVENUES = {
    "tax_revenues": ("Výnosy z daní", "podiel na dani z príjmov, daň z nehnuteľností a miestne dane"),
    "other_rev": ("Ostatné výnosy", "služby, nájomné, pokuty, predaj majetku"),
    "transfers_rev": ("Transfery", "dotácie od štátu a z fondov, odvody mestských škôl a zariadení"),
    "fee_revenues": ("Výnosy z poplatkov", "najmä poplatok za komunálny odpad"),
}


def expenses(c: SimpleNamespace) -> dict[str, tuple[str, str]]:
    last = c.last
    worn = (
        ("Odpisy majetku", "opotrebenie majetku, mesto pri ňom nikomu neplatí")
        if c.city.without_provisions
        else (
            "Odpisy a rezervy",
            f"z toho odpisy majetku {eur_m(last['asset_depreciation'], 1)}, pri ktorých peniaze z účtu neodchádzajú",
        )
    )
    return {
        "transfers_exp": ("Transfery", "mestské organizácie, školy a dopravca MHD"),
        "personnel": ("Osobné náklady", "mzdy a odvody zamestnancov mesta"),
        "services": ("Služby", "opravy, údržba, odvoz odpadu a iné zmluvné služby"),
        "worn": worn,
        "materials": ("Materiál a energie", ""),
        "other_exp": ("Ostatné náklady a úroky", f"z toho úroky z úverov {eur_m(last['interest_exp'], 1)}"),
    }


def defaults(c: SimpleNamespace) -> dict:
    city, first, last, prev, legal = c.city, c.first, c.last, c.prev, c.legal
    kons_last = c.kons_by_year[last["year"]]
    min_int = min(c.indiv, key=lambda r: r["interest_exp"])
    peak_cash = max(c.indiv, key=lambda r: r["cash"])
    peak_ratio = max(c.limits, key=lambda r: r["debt_pct"])
    wave = c.indiv[1:]
    invested = sum(c.history_by_year[r["year"]]["capital_expenses"] for r in wave)
    grants = sum(c.history_by_year[r["year"]]["capital_grants"] for r in wave)
    change = last["debt"] - first["debt"]
    losses = [str(r["year"]) for r in c.indiv if r["net_result"] < 0]
    if len(losses) > 1:
        loss_years = f" V strate bolo v rokoch {', '.join(losses[:-1])} a {losses[-1]}."
    else:
        loss_years = f" V strate bolo len v roku {losses[0]}." if losses else ""
    net_words = "účtovnou stratou" if last["net_result"] < 0 else "účtovným ziskom"
    in_loss = sorted((e for e in c.entities if e["net_result"] < 0), key=lambda e: e["net_result"])
    borrowers = sorted((e for e in c.entities if e["bank_loans"] > 0), key=lambda e: -e["bank_loans"])[:2]
    source = f"<a href=\"{RUZ_ENTITY_URL.format(city.ruz_id)}\">"

    texts = {
        "headline": f"Dlh {city.genitive} v roku {last['year']}: {eur_m(last['debt'], 1)}",
        "description": f"Koľko {city.name} dlhuje, koľko investuje, odkiaľ má peniaze a ako hospodária mestské firmy. Údaje sú z oficiálnych zdrojov.",
        "lead": (
            f"Na konci roka {last['year']} dlhovalo mesto <strong>{eur_m(last['debt'], 1)}</strong> ({eur(last['debt_per_capita'])} "
            f"na obyvateľa s trvalým pobytom). Na konci roka {first['year']} to bolo {eur_m(first['debt'], 1)}. "
            f"Ceny na Slovensku za ten čas vzrástli o {fmt_pct(c.price_growth * 100, 0)}. Dlh smie podľa zákona tvoriť najviac 60 % "
            f"bežných príjmov predchádzajúceho roka. V roku {legal['year']} tvoril <strong>{fmt_pct(legal['debt_pct'], 2)}</strong>."
        ),
        "figures": [
            (f"dlh mesta na konci roka {last['year']} ({eur(last['debt_per_capita'])} na obyvateľa)", eur_m(last["debt"], 1)),
            (f"peniaze na bankových účtoch mesta na konci roka {last['year']} (o rok skôr {eur_m(prev['cash'], 1)})", eur_m(last["cash"], 1)),
            (f"bankové úvery mesta spolu s mestskými firmami na konci roka {last['year']}", eur_m(kons_last["bank_loans"], 1)),
        ],
        "intro_note": (
            f"Údaje sú z účtovných závierok mesta a mestských organizácií za roky {first['year']} až {last['year']}, ktoré zverejňuje "
            "ministerstvo financií v Registri účtovných závierok (RÚZ), a z dokumentov mesta. Osobné údaje na stránke nie sú."
        ),
        "debt_text": (
            f"Do roka musí mesto splatiť {eur_m(last['short_term_loans'], 1)} a zvyšných {eur_m(last['long_term_loans'], 1)} neskôr. "
            f"Úroky ho v roku {last['year']} stáli <strong>{eur_m(last['interest_exp'], 1)}</strong>. "
            f"Od roku {first['year']} boli najnižšie v roku {min_int['year']} ({eur_m(min_int['interest_exp'], 1)})."
        ),
        "debt_note": f"Najviac peňazí na účtoch malo mesto na konci roka {peak_cash['year']} ({eur_m(peak_cash['cash'], 1)}).",
        "limits_text": (
            "Dlh sa podľa zákona porovnáva s bežnými príjmami za predchádzajúci rok. Keď dosiahne 50 %, mesto musí prijať opatrenia na jeho zníženie. "
            f"Nad 60 % si už nesmie požičať. V roku {legal['year']} tvoril dlh <strong>{fmt_pct(legal['debt_pct'], 2)}</strong> týchto príjmov. "
            f"Od roku {c.limits[0]['year']} bol podiel najvyšší v roku {peak_ratio['year']} ({fmt_pct(peak_ratio['debt_pct'], 2)})."
        ),
        "limits_note": "Podiel vypočítalo mesto podľa § 17 zákona č. 583/2004 Z. z.",
        "peers_text": (
            f"{city.name} dlhovala bankám a štátu {fmt_pct(c.own_peer['debt_pct'], 1)} svojich ročných výnosov. "
            f"Medzi porovnávanými krajskými mestami ({len(c.peers)}) je to {'' if c.peer_rank == 1 else f'{c.peer_rank}. '}najvyšší podiel."
        ),
        "peers_note": (
            "Percentá sme vypočítali z účtovných závierok miest v RÚZ, bez rezerv a opravných položiek vo výnosoch. "
            "Zákonný ukazovateľ je iný, lebo sa počíta z bežných príjmov predchádzajúceho roka. Bratislava a Košice odovzdávajú časť daní mestským častiam, ktorých výnosy ani dlhy v grafe nie sú."
        ),
        "invest_text": (
            f"V rokoch {wave[0]['year']} až {last['year']} minulo mesto na investície (v rozpočte sú to kapitálové výdavky) "
            f"<strong>{eur_m(invested, 1)}</strong>. Z grantov na investície dostalo {eur_m(grants, 1)}. Dlh za ten čas "
            f"{'narástol' if change >= 0 else 'klesol'} o <strong>{eur_m(abs(change), 1)}</strong>."
        ),
        "result_text": "",
        "result_note": "Prijaté úvery, splátky a iné finančné operácie v grafe nie sú.",
        "accounts_text": (
            f"Rok {last['year']} uzavrelo mesto s {net_words} <strong>{eur_m(abs(last['net_result']), 1)}</strong>.{loss_years} "
            f"Ročné výnosy od roku {first['year']} narástli z {eur_m(first['rev_net'], 1)} na {eur_m(last['rev_net'], 1)}, "
            f"náklady z {eur_m(first['exp_net'], 1)} na {eur_m(last['exp_net'], 1)}."
        ),
        "provisions_note": "Výnosy a náklady uvádzame bez rezerv a opravných položiek." if city.without_provisions else "",
        "net_note": (
            f"Do nákladov sa počítajú aj odpisy, teda opotrebenie majetku ({eur_m(last['asset_depreciation'], 1)} v roku {last['year']}). "
            "Peniaze pri nich z účtu neodchádzajú."
        ),
        "sources_text": (
            f"Dane tvoria {pct(last['tax_revenues'], last['rev_net'], 0)} výnosov mesta. Transfery organizáciám a školám tvoria "
            f"{pct(last['transfers_exp'], last['exp_net'], 0)} nákladov, mzdy a odvody zamestnancov mesta {pct(last['personnel'], last['exp_net'], 0)}."
        ),
        "revenues": REVENUES,
        "expenses": expenses(c),
        "taxes_text": "Podiel na dani z príjmov posiela mestu štát. Daň z nehnuteľností si mesto určuje a vyberá samo.",
        "taxes_note": "V grafe a tabuľke sú peniaze, ktoré mesto v danom roku prijalo a zaplatilo.",
        "budget_total": "Výdavky spolu",
        "budget_revenue_total": "Príjmy spolu",
        "budget_text": "",
        "programs_text": "V každej sume sú bežné aj kapitálové výdavky, samotné investície uvádzame pod ňou.",
        "items_text": "",
        "budget_note": "Percentá ukazujú, akú časť upraveného rozpočtu mesto už prijalo alebo minulo.",
        "watch_heading": "Mzdy, pokuty, záväzky a granty",
        "watch_text": (
            f"Osobné náklady samotného mesta, teda mzdy a odvody jeho zamestnancov, stúpli z {eur_m(first['personnel'], 1)} v roku {first['year']} "
            f"na {eur_m(last['personnel'], 1)} v roku {last['year']}. Ceny na Slovensku za ten čas vzrástli o {fmt_pct(c.price_growth * 100, 0)}."
        ),
        "cards": [
            (
                f"Osobné náklady mesta ({last['year']})",
                eur_m(last["personnel"], 1),
                f"O rok skôr {eur_m(prev['personnel'], 1)}. S mestskými školami, organizáciami a firmami spolu {eur_m(kons_last['personnel'], 1)}.",
            ),
            (
                f"Neuhradené faktúry od dodávateľov ({last['year']})",
                eur_m(last["suppliers_payable"], 1),
                f"O rok skôr {eur_m(prev['suppliers_payable'], 1)}. Patria sem aj faktúry pred splatnosťou.",
            ),
            (
                f"Výnosy budúcich období ({last['year']})",
                eur_m(last["deferred_grants"], 1),
                "Sú to najmä investičné dotácie, ktoré mesto účtuje do výnosov postupne, počas životnosti stavieb (účet 384).",
            ),
        ],
        "watch_note": "Inflácia: harmonizovaný index spotrebiteľských cien, Eurostat.",
        "companies_text": "",
        "group_text": (
            "Mesto zostavuje aj konsolidovanú závierku, v ktorej je spolu so svojimi školami, organizáciami a firmami, ktoré ovláda. "
            f"Na konci roka {last['year']} mali spolu bankové úvery <strong>{eur_m(kons_last['bank_loans'], 1)}</strong>, "
            f"z toho samotné mesto {eur_m(last['bank_loans'], 1)}. Ich majetok mal hodnotu <strong>{eur_m(kons_last['assets'], 1)}</strong>."
        ),
        "group_note": "Po kliknutí na názov firmy alebo organizácie sa otvoria jej závierky v RÚZ.",
        "method": [
            f"<strong>Účtovná závierka a rozpočet.</strong> Výnosy, náklady, úvery a majetok sú zo závierok v {source}Registri účtovných závierok MF SR</a>. "
            "Účtovníci ich priraďujú k roku, s ktorým súvisia, aj keď sa platilo inokedy. Dane a investície sú z rozpočtov, v ktorých sú peniaze, "
            "ktoré mesto prijalo a zaplatilo. Čísla z týchto dvoch zdrojov preto priamo neporovnávajte.",
            "<strong>Dlh na obyvateľa.</strong> Dlh k 31. decembru delíme počtom obyvateľov s trvalým pobytom.",
        ],
        "sources": f"{source}Register účtovných závierok MF SR ({city.name}, IČO {city.ico}, a mestské organizácie)</a> a dokumenty mesta",
    }
    if c.entities:
        debts = [f"{escape(e['name'])} ({eur_m(e['bank_loans'], 1)})" for e in borrowers]
        loss = f" V strate skončilo {len(in_loss)} z {len(c.entities)}, najväčšiu stratu má {escape(in_loss[0]['name'])} ({eur_m(-in_loss[0]['net_result'], 1)})." if in_loss else ""
        owed = f" Bankám najviac dlhujú {' a '.join(debts)}." if borrowers else ""
        texts["companies_text"] = f"V tabuľke sú organizácie a firmy mesta.{loss}{owed} Sumy platia za celú firmu, aj keď mesto vlastní len jej časť."
    if c.budget:
        cap = c.budget["expenses"]["capital"]
        texts["budget_text"] = (
            f"Na investície si mesto na rok {c.budget['year']} schválilo {eur_m(cap['approved'], 1)} a počas roka túto sumu "
            f"{'znížilo' if cap['amended'] < cap['approved'] else 'zvýšilo'} na {eur_m(cap['amended'], 1)}. "
            f"Do {day(c.until)} minulo {eur_m(cap['executed'], 1)} ({fmt_pct(cap['pct'], 1)})."
        )
    if c.results:
        result = c.results[-1]
        texts["result_text"] = (
            f"Celý rozpočet skončil v roku {result['year']} {'so schodkom' if result['result'] < 0 else 's prebytkom'} "
            f"<strong>{eur_m(abs(result['result']), 1)}</strong>."
        )
    return texts
