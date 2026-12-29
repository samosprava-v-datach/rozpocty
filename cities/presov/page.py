"""Settings and own sentences of the page about Prešov. The name is masculine, so the shared sentences with a verb do not fit."""

from datetime import date
from html import escape

from common.charts import day, eur, eur_k, eur_m, fmt_pct, pct
from common.city import City
from common.texts import REVENUES, RUZ_ENTITY_URL

CITY = City(
    slug="presov",
    name="Prešov",
    genitive="Prešova",
    ico="00327646",
    ruz_id=2217,
    fines_name="Vybrané pokuty a penále",
    fines_in_thousands=True,
)
REGISTER = RUZ_ENTITY_URL.format(CITY.ruz_id)
PORTAL = "https://egov.presov.sk/Default.aspx?NavigationState=801:0:"
PLACES = ("", "druhý ", "tretí ", "štvrtý ", "piaty ", "šiesty ", "siedmy ", "ôsmy ")


def texts(c) -> dict:
    first, last, prev, account, budget, docs, until = c.first, c.last, c.prev, c.account, c.budget, c.docs, c.until
    legal, history_by_year, indiv = c.legal, c.history_by_year, c.indiv
    typed_budget = c.official["budget"]
    debt_rows = {r["year"]: r for r in c.official["statutory_debt"]["rows"]}
    debt = debt_rows[last["year"]]
    kons_last = c.kons_by_year[last["year"]]
    min_int = min(indiv, key=lambda r: r["interest_exp"])
    peak_cash = max(indiv, key=lambda r: r["cash"])
    peak_ratio = max(c.limits, key=lambda r: r["debt_pct"])
    wave = indiv[1:]
    invested = sum(history_by_year[r["year"]]["capital_expenses"] for r in wave)
    grants = sum(history_by_year[r["year"]]["capital_grants"] for r in wave)
    principal_paid = account["bank_principal_paid"] + account["claims_principal_paid"] + account["state_principal_paid"]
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
    losses = [str(r["year"]) for r in indiv if r["net_result"] < 0]
    cap = budget["expenses"]["capital"]
    later = typed_budget["capital_later"]
    top_program = budget["programs"][0]
    top_cap = max(budget["programs"], key=lambda p: p["capital"]["executed"])
    in_loss = sorted((e for e in c.entities if e["net_result"] < 0), key=lambda e: e["net_result"])
    loss_names = [f"{escape(e['name'])} ({eur_k(-e['net_result'])})" for e in in_loss]
    if not in_loss:
        loss_sentence = "Žiadna z nich neskončila v strate."
    elif len(in_loss) == 1:
        loss_sentence = f"Stratu má len {loss_names[0]}."
    else:
        loss_sentence = f"Stratu majú {', '.join(loss_names[:-1])} a {loss_names[-1]}."
    borrowers = sorted((e for e in c.entities if e["bank_loans"] > 0), key=lambda e: -e["bank_loans"])[:2]
    borrower_text = " a ".join(f"{escape(e['name'])} ({eur_m(e['bank_loans'], 1)})" for e in borrowers)
    reserve_used = account["reserve_fund_stadium"] + account["reserve_fund_transport"]
    interest = {year: r["accrued_interest"] for year, r in debt_rows.items() if r["accrued_interest"]}
    interest_notes = ", ".join(
        f"<a href=\"{escape(c.official['documents'][f'notes_tables_{year}']['url'])}\" target=\"_blank\" rel=\"noopener\">{year}</a>" for year in interest
    )
    residents = lambda year: f"{history_by_year[year]['residents']:,}".replace(",", "\u00a0")
    return {
        "headline": f"Dlh Prešova sa od roku {first['year']} zvýšil o {fmt_pct((last['debt'] / first['debt'] - 1) * 100, 0)}",
        "description": "Koľko Prešov dlhuje, koľko investuje, odkiaľ má peniaze a ako hospodária mestské firmy. Všetko z oficiálnych údajov.",
        "lead": f"""Na konci roka {last["year"]} dlhoval Prešov <strong>{eur_m(last["debt"], 1)}</strong>, teda {eur(last["debt_per_capita"])} na každého obyvateľa s trvalým pobytom. Na konci roka {first["year"]} to bolo {eur_m(first["debt"], 1)}. Ceny na Slovensku za ten čas vzrástli o {fmt_pct(c.price_growth * 100, 0)}. Podľa zákona smie dlh dosiahnuť najviac 60 % bežných príjmov predchádzajúceho roka, Prešov bol v roku {legal["year"]} na <strong>{fmt_pct(legal["debt_pct"], 2)}</strong>.""",
        "figures": [
            (f"""dlh mesta na konci roka {last["year"]} ({eur(last["debt_per_capita"])} na obyvateľa)""", eur_m(last["debt"], 1)),
            (f"""peniaze na bankových účtoch mesta na konci roka {last["year"]} (o rok skôr {eur_m(prev["cash"], 1)})""", eur_m(last["cash"], 1)),
            (f"""bankové úvery mesta a firiem, ktoré ovláda, na konci roka {last["year"]} (bez výpomoci od štátu)""", eur_m(kons_last["bank_loans"], 1)),
        ],
        "intro_note": f"""Údaje sú z účtovných závierok mesta a mestských organizácií za roky {first["year"]} až {last["year"]}, ktoré zverejňuje ministerstvo financií v Registri účtovných závierok (RÚZ), a zo záverečných účtov a správ mesta. Osobné údaje na stránke nie sú.""",
        "debt_text": [
            f"""Najväčšiu časť dlhu tvoria bankové úvery ({eur_m(debt["bank_loans"], 1)}). Ďalších {eur_m(debt["assigned_claims"], 1)} dlhuje mesto banke za opravy ciest, lebo stavebné firmy jej svoje pohľadávky postúpili. Štátu má vrátiť {eur_m(debt["state_aid"], 1)} z výpomoci, ktorú dostalo počas pandémie. Úroky ho v roku {last["year"]} stáli <strong>{eur_k(last["interest_exp"])}</strong>, od roku {first["year"]} boli najnižšie v roku {min_int["year"]} ({eur_k(min_int["interest_exp"])}). V roku {account["year"]} si od bánk požičalo {eur_m(account["loans_received"], 1)} a na istinách dlhu splatilo {eur_m(principal_paid, 1)}.""",
            f"""Od januára do {day(until)} si mesto od bánk požičalo {eur_m(budget["loans_received"], 1)} a na istinách im splatilo {eur_m(budget["principal_paid"], 1)} ({docs["report_tables_2026"]}, s. 9, 19 a 24). Hlavný kontrolór v stanovisku k rozpočtu na rok {budget["year"] + 1} uvádza, že k 1. januáru {budget["year"] + 1} sa predpokladá zadlženosť mesta {fmt_pct(typed_budget["debt_forecast_pct"], 2)} ({docs["controller_2027"]}, s. 23).""",
        ],
        "debt_note": f"""K rastu dlhu v rokoch 2016 a 2017 prispeli aj záväzky za práce na cestách, ktoré stavebné firmy postúpili banke. V celej výške ich mesto do dlhu počíta od roku 2016. Na konci roka 2016 to bolo {eur_m(debt_rows[2016]["assigned_claims"], 1)}, o rok neskôr {eur_m(debt_rows[2017]["assigned_claims"], 1)} ({docs["account_2016"]}, s. 22 a 26, {docs["account_2017"]}, s. 23 a 26). Od roku {first["year"]} malo mesto najviac peňazí na účtoch na konci roka {peak_cash["year"]} ({eur_m(peak_cash["cash"], 1)}). Úvery zo Štátneho fondu rozvoja bývania ({eur_m(account["housing_fund_loans"], 1)} na konci roka {account["year"]}) sa do dlhu podľa zákona nezapočítavajú. Zdroj údajov o dlhu v roku {account["year"]}: {docs["account_2025"]} (s. 31 až 38).""",
        "limits_text": f"""Dlh sa podľa zákona porovnáva s bežnými príjmami za predchádzajúci rok. Od 50 % musí mesto prijať opatrenia na jeho zníženie, nad 60 % si už nesmie požičať. V roku {legal["year"]} bol dlh na <strong>{fmt_pct(legal["debt_pct"], 2)}</strong>, od roku {c.limits[0]["year"]} bol najvyššie v roku {peak_ratio["year"]} ({fmt_pct(peak_ratio["debt_pct"], 2)}). Ročné splátky istín a úrokov smú podľa zákona tvoriť najviac 25 % bežných príjmov predchádzajúceho roka, od ktorých sa odpočítajú najmä dotácie. V Prešove to v roku {account["year"]} bolo {fmt_pct(account["service_pct"], 2)}.""",
        "limits_note": f"""Podiely vypočítalo mesto podľa § 17 zákona č. 583/2004 Z. z. Zdroj: {docs["account_2025"]} (s. 38), za staršie roky {docs["archive"]}. Podiel za každý rok sme prepočítali z dlhu a bežných príjmov a súhlasí. Do bežných príjmov patria aj štátne peniaze na školy, takže keď ich štát zvýši, podiel dlhu klesne. Pri podieloch za roky 2016 až 2018 mesto k bežným príjmom pripočítalo aj príjmy, ktoré viedlo mimo rozpočtu.""",
        "peers_text": f"""Prešov dlhoval bankám a štátu {fmt_pct(c.own_peer["debt_pct"], 1)} svojich ročných výnosov, čo je {PLACES[c.peer_rank - 1]}najvyšší podiel z ôsmich krajských miest.""",
        "invest_text": [
            f"""V rokoch {wave[0]["year"]} až {last["year"]} minulo mesto na investície (v rozpočte sú to kapitálové výdavky) <strong>{eur_m(invested, 1)}</strong>. Na investičných grantoch dostalo {eur_m(grants, 1)}. Dlh za ten čas narástol o <strong>{eur_m(last["debt"] - first["debt"], 1)}</strong>.""",
            f"""Bežný rozpočet, z ktorého mesto platí prevádzku, skončil v roku {result["year"]} s prebytkom {eur_m(result["current"], 1)}. {current_sentence}""",
        ],
        "result_text": f"""Bežný a kapitálový rozpočet spolu skončili v roku {result["year"]} <strong>{ended(result)}</strong>, o rok skôr {ended(before)}. Mesto v roku {account["year"]} okrem úverov použilo {eur_m(reserve_used, 1)} z rezervného fondu. Z toho {eur_m(account["reserve_fund_stadium"], 1)} išlo na futbalový štadión a {eur_m(account["reserve_fund_transport"], 1)} na stratu dopravného podniku za predchádzajúci rok. Do fondu mesto v tom istom roku vložilo {eur_m(account["reserve_fund_added"], 1)} z prebytku roka {prev["year"]}.""",
        "result_note": f"""Prijaté úvery, splátky a iné finančné operácie v grafe nie sú. Zdroj: {docs["account_2025"]} (s. 4 a 45) a {docs["archive"]}.""",
        "accounts_text": f"""Rok {last["year"]} uzavrelo mesto s {"účtovnou stratou" if last["net_result"] < 0 else "účtovným ziskom"} <strong>{eur_m(abs(last["net_result"]), 1)}</strong>. V strate bolo v rokoch {", ".join(losses[:-1])} a {losses[-1]}. V roku {first["year"]} malo výnosy {eur_m(first["rev_net"], 1)} a náklady {eur_m(first["exp_net"], 1)}, v roku {last["year"]} výnosy {eur_m(last["rev_net"], 1)} a náklady {eur_m(last["exp_net"], 1)}.""",
        "sources_text": f"""Dane tvoria {pct(last["tax_revenues"], last["rev_net"], 0)} výnosov mesta. Transfery, najmä školám, mestským organizáciám a dopravnému podniku, tvoria {pct(last["transfers_exp"], last["exp_net"], 0)} nákladov, mzdy a odvody zamestnancov mesta {pct(last["personnel"], last["exp_net"], 0)}. Na prevádzku hromadnej dopravy v roku {account["year"]} dalo mesto dopravnému podniku {eur_m(account["transport_subsidy"], 1)} a doplatilo mu {eur_m(account["reserve_fund_transport"], 1)} za predchádzajúci rok ({docs["account_2025"]}, s. 15).""",
        "revenues": {**REVENUES, "other_rev": ("Ostatné výnosy", "služby, nájomné, parkovanie, dividendy, pokuty, predaj majetku")},
        "taxes_text": [
            f"""Podiel na dani z príjmov posiela mestu štát. Daň z nehnuteľností si mesto určuje a vyberá samo. V roku 2022 z nej malo {eur_m(history_by_year[2022]["property_tax"], 1)}, v roku {last["year"]} to bolo {eur_m(tax_last["property_tax"], 1)}.""",
            f"""V roku {last["year"]} dostalo mesto z dane z príjmov o {eur_m(tax_before["income_tax"] - tax_last["income_tax"], 1)} menej ako o rok skôr. Hlavný kontrolór to vysvetľuje najmä tým, že materské školy začal financovať štát a obciam znížil podiel na tejto dani. Na materské školy, ktoré po novom platí štát, dostal Prešov od ministerstva školstva {eur_m(account["kindergarten_grant"], 1)} za rok {account["year"]}.""",
        ],
        "taxes_note": f"""Ide o peniaze, ktoré mesto a jeho rozpočtové organizácie v danom roku naozaj prijali a zaplatili. Zdroj: {docs["archive"]}, obe dane a kapitálové granty za rok 2014 {docs["notes_tables_2014"]}. Materské školy: {docs["controller_2025"]} (s. 8) a {docs["account_2025"]} (s. 49).""",
        "budget_text": f"""Rozpočet zahŕňa aj mestské školy a zariadenia pre seniorov. Grafy a tabuľka v tejto časti ukazujú stav k {day(until)}. Na investície si mesto na rok {budget["year"]} schválilo {eur_m(cap["approved"], 1)} a do {day(until)} túto sumu {"znížilo" if cap["amended"] < cap["approved"] else "zvýšilo"} na {eur_m(cap["amended"], 1)}. K tomuto dňu z nej minulo {eur_m(cap["executed"], 1)}, teda {fmt_pct(cap["pct"], 1)}. Do {day(date.fromisoformat(later["until"]))} to bolo {eur_m(later["executed"], 1)} ({docs["controller_2027"]}, s. 22).""",
        "programs_text": f"""Najviac peňazí išlo na program {escape(top_program["name"])}, spolu {eur_m(top_program["executed"], 1)}. Patria doň aj štátne peniaze pre školy. Sumy zahŕňajú bežné aj kapitálové výdavky, investície sú pod nimi uvedené aj samostatne. Splátky úverov a iné finančné operácie v programoch nie sú.""",
        "items_text": f"""V tabuľke je osem programov, ktoré do {day(until)} minuli na investície najviac. Z kapitálových výdavkov pripadlo {pct(top_cap["capital"]["executed"], cap["executed"], 0)} na program {escape(top_cap["name"])}.""",
        "budget_note": f"""Percentá ukazujú, akú časť upraveného rozpočtu mesto už prijalo alebo minulo. Nízke čerpanie investícií mesto vysvetľuje tým, že projekty platené z externých zdrojov boli v polovici roka ešte v počiatočnej fáze. Zdroj: {docs["report_2026"]} (s. 1 a 3) a {docs["programs_2026"]}. Vo vyhodnotení programov dve sumy nesúhlasia so súčtami mesta, preto sme bežné výdavky programov Ekonomika a financie (po úprave) a Územný rozvoj mesta (schválené) dopočítali zo súčtov ({docs["report_tables_2026"]}, s. 47). Novšie čísla samotného mesta bez škôl a zariadení pre seniorov sú na <a href="{PORTAL}" target="_blank" rel="noopener">portáli eGov mesta Prešov</a>.""",
        "watch_heading": "Mzdy, pokuty, záväzky a rezervný fond",
        "watch_text": f"""Osobné náklady samotného mesta, teda mzdy a odvody jeho zamestnancov, dosiahli {eur_m(last["personnel"], 1)} v roku {last["year"]}. V roku {first["year"]} to bolo {eur_m(first["personnel"], 1)}. Ceny na Slovensku za ten čas vzrástli o {fmt_pct(c.price_growth * 100, 0)}.""",
        "watch_note": f"""Pokuty: záverečné účty mesta, bez rozpočtových organizácií, rok {account["year"]} {docs["account_2025"]} (s. 7). Po splatnosti: {docs["notes_tables_2025"]} (tabuľky č. 4 a 8). Rezervný fond: {docs["account_2025"]} (s. 45). Inflácia: harmonizovaný index spotrebiteľských cien, Eurostat.""",
        "cards": [
            (
                f"""Osobné náklady mesta ({last["year"]})""",
                eur_m(last["personnel"], 1),
                f"""O rok skôr {eur_m(prev["personnel"], 1)}. S mestskými školami, organizáciami a firmami spolu {eur_m(kons_last["personnel"], 1)}.""",
            ),
            (
                f"""Vybrané pokuty a penále ({last["year"]})""",
                eur_k(c.fines[last["year"]]),
                f"""Z toho {eur_k(account["police_fines"])} vybrala mestská polícia. O rok skôr to bolo spolu {eur_k(c.fines[prev["year"]])}.""",
            ),
            (
                f"""Neuhradené faktúry od dodávateľov ({last["year"]})""",
                eur_m(last["suppliers_payable"], 1),
                f"""O rok skôr {eur_m(prev["suppliers_payable"], 1)}. Zo všetkých záväzkov mesta bolo na konci roka po splatnosti {eur_k(account["overdue_payables"])}.""",
            ),
            (
                f"""Dlhy voči mestu po splatnosti ({account["year"]})""",
                eur_m(account["overdue_receivables"], 1),
                f"""O rok skôr {eur_m(account["overdue_receivables_previous"], 1)}. Ide o sumu pred odpočítaním opravných položiek.""",
            ),
            (
                f"""Rezervný fond na konci roka {account["year"]}""",
                eur_m(account["reserve_fund_end"], 1),
                f"""Na začiatku roka v ňom bolo {eur_m(account["reserve_fund_start"], 1)}. Mesto doň vložilo {eur_m(account["reserve_fund_added"], 1)} a použilo {eur_m(reserve_used, 1)}.""",
            ),
            (
                f"""Výnosy budúcich období ({last["year"]})""",
                eur_m(last["deferred_grants"], 1),
                "Sú to najmä investičné dotácie, ktoré mesto účtuje do výnosov postupne, počas životnosti stavieb (účet 384).",
            ),
        ],
        "companies_text": f"""V tabuľke sú firmy, v ktorých má mesto aspoň 45 %, jeho jediná príspevková organizácia a obe zariadenia pre seniorov. {loss_sentence} Bankám najviac dlhujú {borrower_text}. Sumy platia za celú firmu, aj keď mesto vlastní len jej časť.""",
        "group_text": f"""Mesto zostavuje aj konsolidovanú závierku, v ktorej je spolu so svojimi školami, organizáciami a firmami, ktoré ovláda. Na konci roka {last["year"]} mala celá skupina bankové úvery <strong>{eur_m(kons_last["bank_loans"], 1)}</strong>, z toho samotné mesto {eur_m(last["bank_loans"], 1)} vrátane dlhu za opravy ciest. Výpomoc od štátu v nich nie je. Úvery firmy SPRAVBYTKOMFORT v tejto sume nie sú, pretože mesto v nej má len 45 %. Majetok celej skupiny mal hodnotu <strong>{eur_m(kons_last["assets"], 1)}</strong>.""",
        "group_note": f"""Úvery firiem sa do zákonného limitu dlhu nerátajú. V tabuľke firiem nie sú mestské školy, ktorých výdavky sú priamo v rozpočte mesta, ani Východoslovenská vodárenská spoločnosť, v ktorej má mesto 8,04 %. Podiely sú z konca roka {last["year"]}. Zdroj: {docs["notes_2025"]} (s. 10 a 11) a {docs["consolidated_notes_2025"]} (s. 1, 4 a 6). Po kliknutí na názov sa otvoria závierky v RÚZ.""",
        "method": [
            f"""<strong>Účtovná závierka a rozpočet.</strong> Výnosy, náklady, úvery a majetok sú zo závierok v <a href="{REGISTER}">Registri účtovných závierok MF SR</a>. Účtovníci ich priraďujú k roku, s ktorým súvisia, aj keď sa platilo inokedy. Príjmy, výdavky, dane, granty a investície sú zo záverečných účtov a z výkazov, ktoré mesto zverejňuje ako údaje o rozpočte, dane a granty za rok 2014 z poznámok k účtovnej závierke. V týchto dokumentoch sú peniaze, ktoré mesto a jeho rozpočtové organizácie naozaj prijali a zaplatili, vrátane štátnych peňazí pre školy. Čísla zo závierok a z rozpočtov sa preto nedajú priamo porovnávať.""",
            f"""<strong>Rozpočet pred rokom 2018.</strong> Do roku 2017 viedlo mesto časť príjmov a výdavkov, najmä školských, mimo rozpočtu (v roku 2015 to bolo {eur_m(c.official["statutory_debt"]["unbudgeted_revenues"]["2015"], 1)} príjmov, {docs["account_2015"]}, s. 40 a 41). V bežných príjmoch a výdavkoch za tieto roky ich neuvádzame, takže sa s novšími rokmi dajú porovnať iba približne.""",
            f"""<strong>Dlh.</strong> Uvádzame dlh podľa zákona, ako ho každý rok vyčíslilo mesto. Sumu za každý rok sme porovnali so súvahou. V rokoch 2014 a 2015 mesto do dlhu počítalo aj investičné dodávateľské úvery, ktoré súvaha nemá medzi úvermi ({eur_m(debt_rows[2014]["other_loans"], 2)} a {eur_m(debt_rows[2015]["other_loans"], 2)}, {docs["account_2014"]}, s. 28, a {docs["account_2015"]}, s. 27). Od roku 2016 z dodávateľských úverov do dlhu počíta len tie, ktoré firmy postúpili banke. Sú to záväzky za práce na cestách, ktoré robili Doprastav, Eurovia a neskôr aj Inžinierske stavby ({docs["account_2016"]}, s. 26, a {docs["account_2018"]}, s. 32). Záväzky, ktoré spláca priamo dodávateľom, od roku 2016 v dlhu neuvádza. Patrí k nim záväzok za investície do mestskej haly, z ktorého na konci roka {account["year"]} zostávalo splatiť {eur_m(account["tatran_debt"], 1)} ({docs["notes_2025"]}, s. 16). Od roku {min(interest)} je dlh podľa zákona o {eur_k(min(interest.values()))} až {eur_k(max(interest.values()))} nižší ako v súvahe, ktorá k úverom pripočítava aj úroky za posledné dni roka (poznámky k závierkam, tabuľka č. 9, roky {interest_notes}).""",
            f"""<strong>Výpomoc od štátu.</strong> Z peňazí požičaných v rokoch 2020 a 2021 zmenil štát v roku 2023 na nenávratnú pomoc {eur_m(account["state_aid_forgiven"], 1)} ({docs["account_2023"]}, s. 30). O túto sumu vtedy dlh klesol bez splácania.""",
            "<strong>Pokuty.</strong> Počítame len pokuty a penále, ktoré mesto naozaj dostalo (rozpočtová položka 222 003).",
            f"""<strong>Dlh na obyvateľa.</strong> Dlh k 31. decembru delíme počtom obyvateľov s trvalým pobytom k rovnakému dňu ({docs["residents"]}). Rad údajov prerušilo sčítanie v roku 2021. Na konci roka 2020 mal Prešov podľa štatistiky {residents(2020)} obyvateľov, o rok neskôr {residents(2021)}. Údaje spred sčítania a po ňom sa preto nedajú presne porovnať.""",
        ],
        "sources": f"""<a href="{REGISTER}">Register účtovných závierok MF SR (Prešov, IČO {CITY.ico}, a mestské organizácie)</a> a {docs["archive"]}""",
    }
