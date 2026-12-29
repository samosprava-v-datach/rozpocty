"""Settings and own sentences of the page about Bratislava."""

from html import escape

from common.charts import day, eur, eur_m, fmt_pct, pct
from common.city import City
from common.texts import REVENUES, RUZ_ENTITY_URL, expenses

CITY = City(
    slug="bratislava",
    name="Bratislava",
    genitive="Bratislavy",
    ico="00603481",
    ruz_id=10882,
    decimals=0,
    without_provisions=True,
    fines_name="Pokuty mestskej polície",
)
REGISTER = RUZ_ENTITY_URL.format(CITY.ruz_id)


def texts(c) -> dict:
    first, last, prev, account, budget, docs, until = c.first, c.last, c.prev, c.account, c.budget, c.docs, c.until
    legal, history, history_by_year, indiv = c.legal, c.history, c.history_by_year, c.indiv
    kons_last = c.kons_by_year[last["year"]]
    personnel_growth, price_growth = c.personnel_growth, c.price_growth
    min_int = min(indiv, key=lambda r: r["interest_exp"])
    peak_cash = max(indiv, key=lambda r: r["cash"])
    peak_ratio = max(c.limits, key=lambda r: r["debt_pct"])
    over_50 = [str(r["year"]) for r in c.limits if r["debt_pct"] >= 50]
    over_text = f"{', '.join(over_50[:-1])} a {over_50[-1]}"
    own_peer, kosice = c.own_peer, next(p for p in c.peers if p["slug"] == "kosice")
    peer_place = "najvyšší podiel" if c.peer_rank == 1 else f"{c.peer_rank}. najvyšší podiel"
    wave = indiv[1:]
    wave_debt = last["debt"] - first["debt"]
    wave_inv = sum(history_by_year[r["year"]]["capital_expenses"] for r in wave)
    wave_grants = sum(history_by_year[r["year"]]["capital_grants"] for r in wave)
    results, result = c.results, c.results[-1]
    current_deficits = [r for r in results if r["current"] < 0]
    if len(current_deficits) == 1:
        d = current_deficits[0]
        current_sentence = f"Okrem roka {d['year']}, keď chýbalo {eur_m(-d['current'], 1)}, bol bežný rozpočet v prebytku každý rok."
    elif current_deficits:
        current_sentence = f"V schodku bol bežný rozpočet v rokoch {', '.join(str(r['year']) for r in current_deficits)}."
    else:
        current_sentence = "Bežný rozpočet bol v prebytku každý rok."
    tax_2023, tax_2024 = history_by_year[2023]["property_tax"], history_by_year[2024]["property_tax"]
    cap = budget["expenses"]["capital"]
    top_program = budget["programs"][0]
    top_cap = max(budget["programs"], key=lambda p: p["capital"]["executed"])
    loan_sentence = (
        f"do {until.day}.\u00a0{until.month}. nový úver nečerpalo" if not budget["loans_received"]
        else f"do {until.day}.\u00a0{until.month}. si požičalo {eur_m(budget['loans_received'], 1)}"
    )
    in_loss = sorted((e for e in c.entities if e["net_result"] < 0), key=lambda e: e["net_result"])
    loss_sentence = (
        f"V strate skončilo {len(in_loss)} z {len(c.entities)}, najväčšiu stratu má {escape(in_loss[0]['name'])} ({eur_m(-in_loss[0]['net_result'], 1)})."
        if in_loss
        else "Žiadna z nich neskončila v strate."
    )
    borrowers = sorted((e for e in c.entities if e["bank_loans"] > 0), key=lambda e: -e["bank_loans"])[:2]
    borrower_text = " a ".join(f"{escape(e['name'])} ({eur_m(e['bank_loans'], 1)})" for e in borrowers)
    return {
        "headline": f"Dlh Bratislavy sa od roku {first['year']} {'zdvojnásobil' if 2 <= last['debt'] / first['debt'] < 3 else 'zvýšil'}",
        "lead": f"""Na konci roka {last["year"]} dlhovalo hlavné mesto <strong>{eur_m(last["debt"], 1)}</strong> ({eur(last["debt_per_capita"])} na obyvateľa s trvalým pobytom). Na konci roka {first["year"]} to bolo {eur_m(first["debt"], 1)}. Ceny na Slovensku za ten čas vzrástli o {fmt_pct(price_growth * 100, 0)}. Dlh smie podľa zákona tvoriť najviac 60 % bežných príjmov predchádzajúceho roka. V roku {legal["year"]} tvoril <strong>{fmt_pct(legal["debt_pct"], 2)}</strong>.""",
        "intro_note": f"""Údaje sú z účtovných závierok mesta a mestských organizácií za roky {first["year"]} až {last["year"]}, ktoré zverejňuje ministerstvo financií v Registri účtovných závierok (RÚZ), zo záverečných účtov mesta a zo stanovísk mestskej kontrolórky. Rozpočty a dlhy 17 mestských častí tu nenájdete, každá hospodári samostatne. Osobné údaje na stránke nie sú.""",
        "debt_text": f"""Do roka musí mesto splatiť {eur_m(last["short_term_loans"], 1)} a zvyšných {eur_m(last["long_term_loans"], 1)} neskôr. Úroky ho v roku {last["year"]} stáli <strong>{eur_m(last["interest_exp"], 1)}</strong>. Od roku {first["year"]} boli najnižšie v roku {min_int["year"]} ({eur_m(min_int["interest_exp"], 1)}). V roku {account["year"]} si požičalo {eur_m(account["loans_received"], 1)} a na istinách splatilo {eur_m(account["principal_paid"], 1)}. V roku {budget["year"]} {loan_sentence} a splatilo {eur_m(budget["principal_paid"], 1)}.""",
        "debt_note": f"""Najviac peňazí na účtoch malo mesto na konci roka {peak_cash["year"]} ({eur_m(peak_cash["cash"], 1)}). Úver od National Development Fund II, z ktorého na konci roka {account["year"]} ostávalo splatiť {eur_m(account["excluded_debt"], 1)}, sa podľa zákona do dlhu nezapočítava ({docs["account_2025"]}, s. 28).""",
        "limits_text": f"""Dlh sa podľa zákona porovnáva s bežnými príjmami za predchádzajúci rok. Od roku {c.limits[0]["year"]} bola Bratislava najbližšie k stropu 60 %, nad ktorým si už nesmie požičať, v roku {peak_ratio["year"]} ({fmt_pct(peak_ratio["debt_pct"], 2)}). Od 50 % musí mesto prijať opatrenia na zníženie dlhu a túto hranicu prekročilo v rokoch {over_text}. V roku {legal["year"]} tvoril dlh <strong>{fmt_pct(legal["debt_pct"], 2)}</strong>. Ročné splátky istín a úrokov majú vlastný limit, 25 % upravených príjmov. Bratislava v roku {account["year"]} splácala {fmt_pct(account["service_pct"], 2)}.""",
        "limits_note": f"""Podiel vypočítalo mesto podľa § 17 zákona č. 583/2004 Z. z. Zdroj: {docs["account_2025"]} (s. 28), staršie roky {docs["accounts_page"]}. Bežné príjmy zahŕňajú aj štátne peniaze na školy, ktoré mesto posiela ďalej. Keď ich štát pridá, podiel dlhu klesne, hoci mestu vlastné peniaze nepribudli.""",
        "peers_text": f"""Bratislava dlhovala bankám a štátu {fmt_pct(own_peer["debt_pct"], 1)} svojich ročných výnosov. Z ôsmich krajských miest je to {peer_place}. Košice, ktoré majú tiež mestské časti s vlastným rozpočtom, dlhovali {fmt_pct(kosice["debt_pct"], 1)}.""",
        "peers_note": "Percentá sme vypočítali z účtovných závierok miest v RÚZ, bez rezerv a opravných položiek vo výnosoch. Zákonný ukazovateľ je iný, lebo sa počíta z bežných príjmov predchádzajúceho roka. Bratislava a Košice odovzdávajú časť daní mestským častiam, ktorých výnosy ani dlhy v grafe nie sú. S ostatnými mestami sa tak dajú porovnať iba približne.",
        "invest_text": [
            f"""V rokoch {wave[0]["year"]} až {last["year"]} minulo mesto na investície (v rozpočte sú to kapitálové výdavky) <strong>{eur_m(wave_inv, 1)}</strong>. Z grantov na investície dostalo {eur_m(wave_grants, 1)}. Dlh za ten čas narástol o <strong>{eur_m(wave_debt, 1)}</strong>.""",
            f"""Bežný rozpočet, z ktorého mesto platí prevádzku, skončil v roku {result["year"]} s prebytkom {eur_m(result["current"], 1)}. {current_sentence}""",
        ],
        "result_text": f"""Bežný a kapitálový rozpočet spolu skončili v roku {result["year"]} so schodkom <strong>{eur_m(-result["result"], 1)}</strong>, o rok skôr so schodkom {eur_m(-results[-2]["result"], 1)}. Okrem úverov mesto v roku {account["year"]} použilo peniaze zo svojich fondov ({eur_m(account["funds_used"], 1)}) a z predchádzajúcich rokov ({eur_m(account["previous_years_money"], 1)}).""",
        "result_note": f"""Prijaté úvery, splátky a iné finančné operácie v grafe nie sú. Po odpočítaní peňazí, ktoré mesto musí podľa zákona presunúť do ďalšieho roka, bol schodok za rok {account["year"]} {eur_m(-account["adjusted_result"], 1)}. Zdroj: {docs["controller_2025"]} (s. 2 až 7) a {docs["accounts_page"]}.""",
        "provisions_note": f"""Výnosy a náklady uvádzame bez rezerv a opravných položiek. Mesto ich každý rok zruší a vytvorí nanovo, takže podobne veľké sumy pribudnú vo výnosoch aj v nákladoch. V roku {prev["year"]} tak vo výnosoch pribudlo {eur_m(prev["provisions_rev"], 1)}, v roku {last["year"]} už iba {eur_m(last["provisions_rev"], 1)}. Keby sme ich započítali, vyzeralo by to, že výnosy mesta klesli.""",
        "net_note": f"""Tu uvádzame oficiálny výsledok zo závierky, vrátane rezerv a opravných položiek. Náklady zvyšujú aj odpisy, teda opotrebenie majetku ({eur_m(last["asset_depreciation"], 1)} v roku {last["year"]}), hoci pri nich mesto nikomu neplatí.""",
        "sources_text": f"""Dane tvoria {pct(last["tax_revenues"], last["rev_net"], 0)} výnosov mesta. Najväčšiu časť nákladov ({pct(last["transfers_exp"], last["exp_net"], 0)}) mesto posiela ďalej ako transfery. Len na prevádzku hromadnej dopravy dalo dopravnému podniku {eur_m(account["transport_subsidy"], 1)} ({docs["account_2025"]}, s. 37). Na mzdy a odvody vlastných zamestnancov išlo {pct(last["personnel"], last["exp_net"], 0)} nákladov.""",
        "taxes_text": [
            f"""Podiel na dani z príjmov posiela mestu štát. Daň z nehnuteľností si mesto určuje a vyberá samo. O obe sa delí s mestskými časťami, ktoré za rok {account["year"]} dostali štvrtinu dane z príjmov ({eur_m(account["income_tax_boroughs"], 1)}) a polovicu dane z nehnuteľností ({eur_m(account["property_tax_boroughs"], 1)}). V grafe je to, čo zostalo hlavnému mestu.""",
            f"""Od januára 2024 mesto zvýšilo sadzby dane z nehnuteľností. V roku 2023 mu z nej zostalo {eur_m(tax_2023, 1)}, o rok neskôr {eur_m(tax_2024, 1)}.""",
        ],
        "taxes_note": f"""V grafe a tabuľke sú peniaze, ktoré mesto v danom roku prijalo a zaplatilo. Bežné príjmy v roku 2025 stúpli najmä preto, že štát začal cez mesto posielať peniaze na materské školy ({eur_m(account["kindergarten_grant"], 1)}). Zdroj: {docs["account_2025"]} (s. 10 až 12, 105, 309 a 310) a {docs["accounts_page"]}.""",
        "programs_text": f"""Najviac peňazí išlo na program {escape(top_program["name"])} ({eur_m(top_program["executed"], 1)}), do ktorého patria aj štátne peniaze pre školy mestských častí. V každej sume sú bežné aj kapitálové výdavky, samotné investície uvádzame pod ňou.""",
        "items_text": f"""Z kapitálových výdavkov do {day(until)} pripadlo {pct(top_cap["capital"]["executed"], cap["executed"], 0)} na program {escape(top_cap["name"])}.""",
        "budget_note": f"""Percentá ukazujú, akú časť upraveného rozpočtu mesto už prijalo alebo minulo. Zdroj: {docs["budget_2026"]}.""",
        "watch_text": f"""Osobné náklady samotného mesta, teda mzdy a odvody jeho zamestnancov, stúpli z {eur_m(first["personnel"], 1)} v roku {first["year"]} na {eur_m(last["personnel"], 1)} v roku {last["year"]}. Aj po očistení o infláciu je to {f"{(1 + personnel_growth) / (1 + price_growth):.1f}".replace(".", ",")}-násobok.""",
        "watch_note": f"""Pokuty a parkovanie: {docs["account_2025"]} (s. 14 a 15). Po splatnosti: {docs["notes_2025"]}. Rezervný fond: {docs["controller_2025"]} (s. 17). Inflácia: harmonizovaný index spotrebiteľských cien, Eurostat.""",
        "companies_text": f"""V tabuľke sú všetky príspevkové organizácie mesta a firmy, v ktorých má mesto aspoň 35 %. {loss_sentence} Bankám najviac dlhujú {borrower_text}. Sumy platia za celú firmu, aj keď mesto vlastní len jej časť.""",
        "group_note": f"""Úvery firiem sa do zákonného limitu dlhu nerátajú. Mestské školy a sociálne zariadenia v tabuľke firiem chýbajú, ich výdavky sú priamo v rozpočte mesta. Dopravný podnik účtuje podľa medzinárodných štandardov (IFRS), jeho údaje sú z PDF: {docs["transport_2025"]}. Po kliknutí na názov sa otvoria závierky v RÚZ.""",
        "cards": [
            (
                f"""Osobné náklady mesta ({last["year"]})""",
                f"""{eur_m(last["personnel"], 1)}""",
                f"""O rok skôr {eur_m(prev["personnel"], 1)}. S mestskými školami, organizáciami a firmami spolu {eur_m(kons_last["personnel"], 1)}.""",
            ),
            (
                f"""Zaplatené pokuty ({account["year"]})""",
                f"""{eur_m(account["fines"], 1)}""",
                f"""O rok skôr {eur_m(account["fines_previous"], 1)}. Patria sem pokuty za parkovanie aj pokuty mestskej polície.""",
            ),
            (
                f"""Príjmy z parkovania a odťahov ({account["year"]})""",
                f"""{eur_m(account["parking"], 1)}""",
                f"""O rok skôr {eur_m(account["parking_previous"], 1)}. Pokuty v tejto sume nie sú.""",
            ),
            (
                f"""Záväzky mesta po splatnosti ({account["year"]})""",
                f"""{eur_m(account["overdue_payables"], 1)}""",
                f"""O rok skôr {eur_m(account["overdue_payables_previous"], 1)}. Neuhradené faktúry od dodávateľov, aj tie pred splatnosťou, boli spolu {eur_m(last["suppliers_payable"], 1)}.""",
            ),
            (
                f"""Dlhy voči mestu po splatnosti ({account["year"]})""",
                f"""{eur_m(account["overdue_receivables"], 1)}""",
                f"""O rok skôr {eur_m(account["overdue_receivables_previous"], 1)}. Časť týchto peňazí mesto možno nevymôže.""",
            ),
            (
                f"""Rezervný fond na konci roka {account["year"]}""",
                f"""{eur_m(account["reserve_fund_end"], 1)}""",
                f"""Na začiatku roka v ňom bolo {eur_m(account["reserve_fund_start"], 1)}.""",
            ),
        ],
        "method": [
            f"""<strong>Účtovná závierka a rozpočet.</strong> Výnosy, náklady, úvery a majetok sú zo závierok v <a href="{REGISTER}">Registri účtovných závierok MF SR</a>. Účtovníci ich priraďujú k roku, s ktorým súvisia, aj keď sa platilo inokedy. Príjmy, výdavky, dane a investície sú zo záverečných účtov. V nich sú peniaze, ktoré mesto a jeho rozpočtové organizácie prijali a zaplatili, vrátane štátnych peňazí pre školy. Čísla z týchto dvoch zdrojov preto priamo neporovnávajte.""",
            f"""<strong>Dlh.</strong> Uvádzame dlh podľa zákona: bankové úvery a návratnú výpomoc od štátu ({eur_m(next(r for r in indiv if r["year"] == 2015)["state_loans"], 1)} v rokoch 2015 až 2018, {eur_m(next(r for r in indiv if r["year"] == 2021)["state_loans"], 1)} v rokoch 2020 až 2022). Sumu za každý rok sme porovnali so súvahou mesta. Rozdiel je len v roku 2023, keď bol v súvahe medzi úvermi aj úver od National Development Fund II.""",
            f"""<strong>Kontrola údajov.</strong> Príjmy a výdavky rozpočtu za roky 2018 až {history[-1]["year"]} sme porovnali s údajmi na portáli <a href="https://data.bratislava.sk/">Open Data Bratislava</a> a zhodujú sa.""",
            "<strong>Pokuty.</strong> Počítame len zaplatené pokuty.",
            f"""<strong>Dlh na obyvateľa.</strong> Dlh k 31. decembru delíme počtom obyvateľov s trvalým pobytom podľa Štatistického úradu. Po sčítaní v roku 2021 štatistici upravili počet obyvateľov zo {f"{history_by_year[2020]['residents']:,}".replace(",", chr(160))} na {f"{history_by_year[2021]['residents']:,}".replace(",", chr(160))}, preto sa roky pred ním a po ňom nedajú presne porovnať.""",
        ],
        "expenses": {**expenses(c), "transfers_exp": ("Transfery", "dopravný podnik, mestské organizácie, školy a sociálne zariadenia")},
        "revenues": {**REVENUES, "other_rev": ("Ostatné výnosy", "služby, nájomné, parkovanie, pokuty, predaj majetku")},
        "watch_heading": "Mzdy, pokuty, záväzky a rezervný fond",
        "sources": f"""<a href="{REGISTER}">Register účtovných závierok MF SR (Bratislava, IČO 00603481, a mestské organizácie)</a>, {docs["accounts_page"]} a <a href="https://data.bratislava.sk/">Open Data Bratislava</a> (pokuty mestskej polície, <a href="https://creativecommons.org/licenses/by/4.0/deed.sk">CC BY 4.0</a>)""",
    }
