"""Settings and own sentences of the page about Košice. The name is plural, so the shared sentences with a verb do not fit."""

from html import escape

from common.charts import day, eur, eur_k, eur_m, fmt_pct, pct
from common.city import City
from common.texts import REVENUES, RUZ_ENTITY_URL

CITY = City(
    slug="kosice",
    name="Košice",
    genitive="Košíc",
    ico="00691135",
    ruz_id=25709,
    fines_name="Zaplatené pokuty a penále",
)
REGISTER = RUZ_ENTITY_URL.format(CITY.ruz_id)
PLACES = ("", "druhý ", "tretí ", "štvrtý ", "piaty ", "šiesty ", "siedmy ", "ôsmy ")


def texts(c) -> dict:
    first, last, prev, account, budget, docs, until = c.first, c.last, c.prev, c.account, c.budget, c.docs, c.until
    legal, history_by_year, indiv = c.legal, c.history_by_year, c.indiv
    typed_budget = c.official["budget"]
    kons_last = c.kons_by_year[last["year"]]
    min_int = min(indiv, key=lambda r: r["interest_exp"])
    peak_cash = max(indiv, key=lambda r: r["cash"])
    bratislava = next(p for p in c.peers if p["slug"] == "bratislava")
    wave = indiv[1:]
    invested = sum(history_by_year[r["year"]]["capital_expenses"] for r in wave)
    grants = sum(history_by_year[r["year"]]["capital_grants"] for r in wave)
    result, before = c.results[-1], c.results[-2]
    ended = lambda r: f"{'so schodkom' if r['result'] < 0 else 's prebytkom'} {eur_m(abs(r['result']), 1)}"
    current_deficits = [r for r in c.results if r["current"] < 0]
    if len(current_deficits) == 1:
        d = current_deficits[0]
        current_sentence = f"Okrem roka {d['year']}, keď chýbalo {eur_m(-d['current'], 1)}, bol bežný rozpočet v prebytku každý rok."
    elif current_deficits:
        current_sentence = f"V schodku bol bežný rozpočet v rokoch {', '.join(str(r['year']) for r in current_deficits)}."
    else:
        current_sentence = "Bežný rozpočet bol v prebytku každý rok."
    tax_last, tax_before = history_by_year[last["year"]], history_by_year[prev["year"]]
    cap = budget["expenses"]["capital"]
    top_program = budget["programs"][0]
    top_cap = max(budget["programs"], key=lambda p: p["capital"]["executed"])
    in_loss = sorted((e for e in c.entities if e["net_result"] < 0), key=lambda e: e["net_result"])
    loss_sentence = (
        f"V strate skončilo {len(in_loss)} z {len(c.entities)}, najväčšiu stratu má {escape(in_loss[0]['name'])} ({eur_m(-in_loss[0]['net_result'], 1)})."
        if in_loss
        else "Žiadna z nich neskončila v strate."
    )
    borrowers = sorted((e for e in c.entities if e["bank_loans"] > 0), key=lambda e: -e["bank_loans"])[:2]
    borrower_text = " a ".join(f"{escape(e['name'])} ({eur_m(e['bank_loans'], 1)})" for e in borrowers)
    residents = lambda year: f"{history_by_year[year]['residents']:,}".replace(",", "\u00a0")
    return {
        "headline": f"Dlh Košíc sa od roku {first['year']} zvýšil o {fmt_pct((last['debt'] / first['debt'] - 1) * 100, 0)}",
        "description": "Koľko Košice dlhujú, koľko investujú, odkiaľ majú peniaze a ako hospodária mestské firmy. Údaje sú z oficiálnych zdrojov.",
        "lead": f"""Na konci roka {last["year"]} dlhovali Košice <strong>{eur_m(last["debt"], 1)}</strong> ({eur(last["debt_per_capita"])} na obyvateľa s trvalým pobytom). Na konci roka {first["year"]} to bolo {eur_m(first["debt"], 1)}. Ceny na Slovensku za ten čas vzrástli o {fmt_pct(c.price_growth * 100, 0)}. Dlh smie podľa zákona tvoriť najviac 60 % bežných príjmov predchádzajúceho roka. V roku {legal["year"]} tvoril <strong>{fmt_pct(legal["debt_pct"], 2)}</strong>.""",
        "intro_note": f"""Údaje sú z účtovných závierok mesta a mestských organizácií za roky {first["year"]} až {last["year"]}, ktoré zverejňuje ministerstvo financií v Registri účtovných závierok (RÚZ), a zo záverečných účtov a výročných správ mesta. Rozpočty a dlhy 22 mestských častí tu nenájdete, každá hospodári samostatne. Osobné údaje na stránke nie sú.""",
        "debt_text": [
            f"""Najväčšiu časť dlhu tvoria bankové úvery ({eur_m(last["bank_loans"], 1)}). Štátu má mesto vrátiť {eur_m(last["state_loans"], 1)} a za úver na opravu ciest a chodníkov dlhuje {eur_m(account["road_loan"], 1)}. Úroky ho v roku {last["year"]} stáli <strong>{eur_k(last["interest_exp"])}</strong>. Od roku {first["year"]} boli najnižšie v roku {min_int["year"]} ({eur_k(min_int["interest_exp"])}). V roku {account["year"]} si požičalo {eur_m(account["loans_received"], 1)} a na istinách splatilo {eur_m(account["principal_paid"], 1)}.""",
            f"""Od januára do {day(until)} si požičalo ďalších {eur_m(budget["loans_received"], 1)} a splatilo {eur_m(budget["principal_paid"], 1)}. K dlhu pribudol aj nový úver na opravu ciest a chodníkov ({eur_m(typed_budget["road_loan"], 1)}), ktorý v požičanej sume nie je. Dlh vtedy dosiahol <strong>{eur_m(typed_budget["debt"], 1)}</strong>, teda {fmt_pct(typed_budget["debt_pct"], 1)} bežných príjmov roka {last["year"]} ({docs["budget_2026"]}, s. 2 a 56 textovej časti a prehľad o stave dlhu).""",
        ],
        "debt_note": f"""Najviac peňazí na účtoch malo mesto na konci roka {peak_cash["year"]} ({eur_m(peak_cash["cash"], 1)}). Úvery zo Štátneho fondu rozvoja bývania ({eur_m(account["housing_fund_loans"], 1)}) a dodávateľské úvery, ktorými mesto platí časť opráv ciest a chodníkov, sa podľa zákona do dlhu nezapočítavajú ({docs["account_2025"]}, časť 13, a {docs["controller_2025"]}, s. 8 a 12).""",
        "limits_note": f"""Podiel vypočítalo mesto podľa § 17 zákona č. 583/2004 Z. z. Zdroj: {docs["report_2025"]} (s. 63), staršie roky {docs["archive"]}. Pre roky 2014 a 2017 sme ho v týchto dokumentoch nenašli, preto sme ho vypočítali z dlhu a bežných príjmov mesta. Za rok 2025 uvádza mesto 24,00 %, z jeho vlastných súm vychádza 24,04 %. Do bežných príjmov patria aj štátne peniaze na školy, takže keď ich štát zvýši, podiel dlhu klesne.""",
        "peers_text": f"""Košice dlhovali bankám a štátu {fmt_pct(c.own_peer["debt_pct"], 1)} svojich ročných výnosov. Z ôsmich krajských miest je to {PLACES[c.peer_rank - 1]}najvyšší podiel. V Bratislave, ktorá má tiež mestské časti s vlastným rozpočtom, to bolo {fmt_pct(bratislava["debt_pct"], 1)}.""",
        "peers_note": f"""Percentá sme vypočítali z účtovných závierok miest v RÚZ, bez rezerv a opravných položiek vo výnosoch. Zákonný ukazovateľ je iný, lebo sa počíta z bežných príjmov predchádzajúceho roka. Košice nevykazujú úver na opravu ciest a chodníkov ({eur_m(account["road_loan"], 1)}) v súvahe medzi bankovými úvermi, preto je ich dlh v tomto grafe nižší ako v prvom. Bratislava a Košice odovzdávajú časť daní mestským častiam, ktorých výnosy ani dlhy v grafe nie sú. S ostatnými mestami sa tak dajú porovnať iba približne.""",
        "invest_text": [
            f"""V rokoch {wave[0]["year"]} až {last["year"]} minulo mesto na investície (v rozpočte sú to kapitálové výdavky) <strong>{eur_m(invested, 1)}</strong>. Z investičných grantov dostalo {eur_m(grants, 1)}. Dlh za ten čas narástol o <strong>{eur_m(last["debt"] - first["debt"], 1)}</strong>.""",
            f"""Bežný rozpočet, z ktorého mesto platí prevádzku, skončil v roku {result["year"]} s prebytkom {eur_m(result["current"], 1)}. {current_sentence}""",
        ],
        "result_text": f"""Bežný a kapitálový rozpočet spolu skončili v roku {result["year"]} <strong>{ended(result)}</strong>, o rok skôr {ended(before)}. Mesto v roku {account["year"]} okrem úverov použilo {eur_m(account["funds_used"], 1)} zo svojich fondov a {eur_m(account["previous_years_money"], 1)}, ktoré mu zostali z predchádzajúcich rokov.""",
        "result_note": f"""Prijaté úvery, splátky a iné finančné operácie v grafe nie sú. Zdroj: {docs["account_2025"]} (s. 3 a 4) a {docs["archive"]}.""",
        "sources_text": f"""Dane tvoria {pct(last["tax_revenues"], last["rev_net"], 0)} výnosov mesta. Transfery organizáciám a školám tvoria {pct(last["transfers_exp"], last["exp_net"], 0)} nákladov, mzdy a odvody zamestnancov mesta {pct(last["personnel"], last["exp_net"], 0)}. Na bežnú prevádzku hromadnej dopravy dalo mesto dopravnému podniku {eur_m(account["transport_subsidy"], 1)} ({docs["account_2025"]}, časť 9, s. 7).""",
        "revenues": {**REVENUES, "other_rev": ("Ostatné výnosy", "služby, nájomné, parkovanie, pokuty, predaj majetku")},
        "taxes_text": [
            f"""Podiel na dani z príjmov posiela mestu štát. Mesto z neho v roku {account["year"]} odovzdalo mestským častiam {eur_m(account["income_tax_boroughs"], 1)}, v grafe je suma, ktorá mu zostala. Daň z nehnuteľností si mesto určuje a vyberá samo. V roku 2023 z nej malo {eur_m(history_by_year[2023]["property_tax"], 1)}, o rok neskôr {eur_m(history_by_year[2024]["property_tax"], 1)}.""",
            f"""V roku {last["year"]} zostalo mestu z dane z príjmov o {eur_m(tax_before["income_tax"] - tax_last["income_tax"], 1)} menej ako o rok skôr. Hlavný kontrolór to vysvetľuje zmenou výpočtu podielu. Na vzdelávanie zároveň mesto dostalo od štátu o {eur_m(account["education_grant_change"], 1)} viac.""",
        ],
        "taxes_note": f"""V grafe a tabuľke sú peniaze, ktoré mesto v danom roku prijalo a zaplatilo. Zdroj: {docs["account_2025"]} (s. 3 a časť 9, s. 1), {docs["controller_2025"]} (s. 7) a {docs["archive"]}.""",
        "programs_text": f"""Najviac peňazí išlo na program {escape(top_program["name"])} ({eur_m(top_program["executed"], 1)}), do ktorého patria aj štátne peniaze pre školy. V sumách sú bežné aj kapitálové výdavky, samotné investície uvádzame pod nimi.""",
        "items_text": f"""Z kapitálových výdavkov do {day(until)} pripadlo {pct(top_cap["capital"]["executed"], cap["executed"], 0)} na program {escape(top_cap["name"])}. Samotná modernizácia električkovej trate na sídlisko Nad jazerom stála {eur_m(typed_budget["tram_track"], 1)}.""",
        "budget_note": f"""Percentá ukazujú, akú časť upraveného rozpočtu mesto už prijalo alebo minulo. Mesto v správe uvádza, že projekty z fondov EÚ bude financovať najmä v druhom polroku. Zdroj: {docs["budget_2026"]}.""",
        "watch_heading": "Mzdy, pokuty, záväzky a rezervný fond",
        "watch_note": f"""Pokuty a parkovanie: {docs["account_2025"]} (časť 8, s. 5). Po splatnosti: {docs["report_2025"]} (s. 52 a 53). Rezervný fond: {docs["account_2025"]} (s. 11). Inflácia: harmonizovaný index spotrebiteľských cien, Eurostat.""",
        "cards": [
            (
                f"""Osobné náklady mesta ({last["year"]})""",
                eur_m(last["personnel"], 1),
                f"""O rok skôr {eur_m(prev["personnel"], 1)}. S mestskými školami, organizáciami a firmami spolu {eur_m(kons_last["personnel"], 1)}.""",
            ),
            (
                f"""Zaplatené pokuty a penále ({last["year"]})""",
                eur_m(c.fines[last["year"]], 1),
                f"""O rok skôr {eur_m(c.fines[prev["year"]], 1)}. Najviac vybrala mestská polícia.""",
            ),
            (
                f"""Príjmy z parkovania ({account["year"]})""",
                eur_m(account["parking"], 1),
                f"""O rok skôr {eur_m(account["parking_previous"], 1)}. Pokuty v tejto sume nie sú.""",
            ),
            (
                f"""Neuhradené faktúry od dodávateľov ({last["year"]})""",
                eur_m(last["suppliers_payable"], 1),
                f"""O rok skôr {eur_m(prev["suppliers_payable"], 1)}. Žiadny záväzok mesta nebol podľa výročnej správy po splatnosti.""",
            ),
            (
                f"""Dlhy voči mestu po splatnosti ({account["year"]})""",
                eur_m(account["overdue_receivables"], 1),
                f"""O rok skôr {eur_m(account["overdue_receivables_previous"], 1)}. Suma je pred odpočítaním opravných položiek.""",
            ),
            (
                f"""Rezervný fond na konci roka {account["year"]}""",
                eur_m(account["reserve_fund_end"], 1),
                f"""Na začiatku roka v ňom bolo {eur_m(account["reserve_fund_start"], 1)}.""",
            ),
        ],
        "companies_text": f"""V tabuľke sú všetky príspevkové organizácie mesta, Stredisko sociálnej pomoci a firmy, v ktorých má mesto aspoň 49 %. {loss_sentence} Bankám najviac dlhujú {borrower_text}. Sumy platia za celú firmu, aj keď mesto vlastní len jej časť.""",
        "group_note": f"""Úvery firiem sa do zákonného limitu dlhu nerátajú. V tabuľke nie sú mestské školy, ktorých výdavky sú priamo v rozpočte mesta, ani firmy, v ktorých má mesto menší podiel: Východoslovenská vodárenská spoločnosť (20,44 %), KOSIT (5 %) a GEOTERM Košice (0,08 %). Zdroj podielov: {docs["report_2025"]}. Po kliknutí na názov sa otvoria závierky v RÚZ.""",
        "method": [
            f"""<strong>Účtovná závierka a rozpočet.</strong> Výnosy, náklady, úvery a majetok sú zo závierok v <a href="{REGISTER}">Registri účtovných závierok MF SR</a>. Účtovníci ich priraďujú k roku, s ktorým súvisia, aj keď sa platilo inokedy. Príjmy, výdavky, dane a investície sú zo záverečných účtov. V nich sú peniaze, ktoré mesto a jeho rozpočtové organizácie prijali a zaplatili, vrátane štátnych peňazí pre školy. Čísla z týchto dvoch zdrojov sa preto nedajú priamo porovnávať.""",
            """<strong>Dlh.</strong> Uvádzame dlh podľa zákona, ako ho každý rok vyčíslilo mesto, a každú sumu sme porovnali so súvahou. Od roku 2024 k dlhu patrí aj úver na opravu ciest a chodníkov, ktorý v súvahe nie je medzi bankovými úvermi. V rokoch 2014 až 2020 mesto do dlhu započítavalo aj úvery zo Štátneho fondu rozvoja bývania (v roku 2020 to bolo 2,5 mil. €), od roku 2021 ich vynecháva. Staršie roky sa preto s novšími dajú porovnať iba približne.""",
            "<strong>Pokuty.</strong> Počítame len zaplatené pokuty a penále (rozpočtová položka 222 003).",
            f"""<strong>Dlh na obyvateľa.</strong> Dlh k 31. decembru delíme počtom obyvateľov s trvalým pobytom k rovnakému dňu podľa Štatistického úradu, ako ho uvádzajú výročné správy mesta. Po sčítaní v roku 2021 štatistici znížili počet obyvateľov z {residents(2020)} na {residents(2021)}, takže údaje spred sčítania a po ňom sa nedajú presne porovnať.""",
        ],
        "sources": f"""<a href="{REGISTER}">Register účtovných závierok MF SR (Košice, IČO 00691135, a mestské organizácie)</a> a {docs["archive"]}""",
    }
