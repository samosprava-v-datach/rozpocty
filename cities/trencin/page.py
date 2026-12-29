"""Settings and own sentences of the page about Trenčín. The name is masculine, so the shared sentences with a verb do not fit."""

from html import escape

from common.charts import day, eur, eur_k, eur_m, fmt_pct, pct
from common.city import City
from common.texts import REVENUES, RUZ_ENTITY_URL

CITY = City(
    slug="trencin",
    name="Trenčín",
    genitive="Trenčína",
    ico="00312037",
    ruz_id=25694,
    fines_name="Vybrané pokuty a penále",
    fines_in_thousands=True,
)
REGISTER = RUZ_ENTITY_URL.format(CITY.ruz_id)
PLACES = ("", "druhý ", "tretí ", "štvrtý ", "piaty ", "šiesty ", "siedmy ", "ôsmy ")


def texts(c) -> dict:
    first, last, prev, account, budget, docs, until = c.first, c.last, c.prev, c.account, c.budget, c.docs, c.until
    legal, history_by_year, indiv = c.legal, c.history_by_year, c.indiv
    typed_budget = c.official["budget"]
    other_loans = {r["year"]: r["other_loans"] for r in c.official["statutory_debt"]["rows"]}
    kons_last = c.kons_by_year[last["year"]]
    low_debt = min(indiv, key=lambda r: r["debt"])
    min_int = min(indiv, key=lambda r: r["interest_exp"])
    peak_cash = max(indiv, key=lambda r: r["cash"])
    peak_ratio = max(c.limits, key=lambda r: r["debt_pct"])
    wave = indiv[1:]
    now, before = history_by_year[last["year"]], history_by_year[prev["year"]]
    invested = sum(history_by_year[r["year"]]["capital_expenses"] for r in wave)
    grants = sum(history_by_year[r["year"]]["capital_grants"] for r in wave)
    change = last["debt"] - first["debt"]
    result, result_before = c.results[-1], c.results[-2]
    ended = lambda r: f"{'so schodkom' if r['result'] < 0 else 's prebytkom'} {eur_m(abs(r['result']), 1)}"
    deficits = [str(r["year"]) for r in c.results if r["current"] < 0]
    current_sentence = f"V schodku bol v rokoch {', '.join(deficits)}." if deficits else f"V prebytku bol každý rok od roku {first['year']}."
    cap = budget["expenses"]["capital"]
    top_program = budget["programs"][0]
    top_cap = max(budget["programs"], key=lambda p: p["capital"]["executed"])
    entity = {e["ico"]: e for e in c.entities}
    water = entity["36302724"]
    in_loss = sorted((e for e in c.entities if e["net_result"] < 0), key=lambda e: e["net_result"])
    losses = " a ".join(f"{escape(e['name'])} ({eur_k(-e['net_result'])})" for e in in_loss)
    loss_sentence = f"So stratou skončili {losses}." if in_loss else "Žiadna z nich neskončila v strate."
    if abs(kons_last["bank_loans"] - last["bank_loans"]) < 1:
        group_loans = f"Bankové úvery v nej ({eur_m(last['bank_loans'], 1)}) má len samotné mesto."
    else:
        group_loans = f"Bankové úvery v nej sú spolu {eur_m(kons_last['bank_loans'], 1)}, z toho samotné mesto {eur_m(last['bank_loans'], 1)}."
    bank_loans = account["loans_received"] - account["environmental_fund_loan"]
    bank_paid = account["principal_paid"] - account["housing_fund_paid"]
    profit = lambda r: f"{'so stratou' if r['net_result'] < 0 else 'so ziskom'} {eur_m(abs(r['net_result']), 1)}"
    small = sorted(budget["programs"], key=lambda p: -p["capital"]["executed"])[8:]
    small_names = " a ".join(escape(p["name"]) for p in small if p["capital"]["executed"] > 0)
    residents = lambda year: f"{history_by_year[year]['residents']:,}".replace(",", "\u00a0")
    return {
        "headline": f"Dlh Trenčína sa od roku {first['year']} {'zvýšil' if change >= 0 else 'znížil'} o {fmt_pct(abs(change) / first['debt'] * 100, 0)}",
        "lead": f"""Na konci roka {last["year"]} dlhoval Trenčín <strong>{eur_m(last["debt"], 1)}</strong>, teda {eur(last["debt_per_capita"])} na každého obyvateľa s trvalým pobytom. Na konci roka {first["year"]} to bolo {eur_m(first["debt"], 1)}, najmenej od roku {first["year"]} dlhoval na konci roka {low_debt["year"]} ({eur_m(low_debt["debt"], 1)}). Ceny na Slovensku od roku {first["year"]} vzrástli o {fmt_pct(c.price_growth * 100, 0)}. Podľa zákona smie dlh dosiahnuť najviac 60 % bežných príjmov predchádzajúceho roka, Trenčín bol v roku {legal["year"]} na <strong>{fmt_pct(legal["debt_pct"], 2)}</strong>.""",
        "figures": [
            (f"""dlh mesta na konci roka {last["year"]} ({eur(last["debt_per_capita"])} na obyvateľa)""", eur_m(last["debt"], 1)),
            (f"""peniaze na bankových účtoch mesta na konci roka {last["year"]} (o rok skôr {eur_m(prev["cash"], 1)})""", eur_m(last["cash"], 1)),
            (f"""výdavky na investície v roku {last["year"]} (o rok skôr {eur_m(before["capital_expenses"], 1)})""", eur_m(now["capital_expenses"], 1)),
        ],
        "intro_note": f"""Údaje sú z účtovných závierok mesta a mestských organizácií za roky {first["year"]} až {last["year"]}, ktoré zverejňuje ministerstvo financií v Registri účtovných závierok (RÚZ), a zo záverečných účtov mesta. Rozpočet zahŕňa mesto aj jeho rozpočtové organizácie, najmä školy. Osobné údaje na stránke nie sú.""",
        "debt_text": [
            f"""Dlh podľa zákona tvorili na konci roka {last["year"]} len bankové úvery. Do roka z nich musí mesto splatiť {eur_m(last["short_term_loans"], 1)}, zvyšných {eur_m(last["long_term_loans"], 1)} neskôr. Úroky ho v roku {last["year"]} stáli <strong>{eur_k(last["interest_exp"])}</strong>, najmenej od roku {first["year"]} to bolo v roku {min_int["year"]} ({eur_k(min_int["interest_exp"])}).""",
            f"""V roku {account["year"]} si mesto od bánk požičalo {eur_m(bank_loans, 1)} a splatilo im {eur_m(bank_paid, 1)}. Dlh podľa zákona sa tak zvýšil z {eur_m(prev["debt"], 1)} na {eur_m(last["debt"], 1)}. V tom istom roku čerpalo aj {eur_m(account["environmental_fund_loan"], 1)} z Environmentálneho fondu ({docs["notes_2025"]}, s. 19) a {eur_k(account["housing_fund_paid"])} splatilo Štátnemu fondu rozvoja bývania ({docs["account_2025"]}, s. 9). Úvery z týchto dvoch fondov mesto do dlhu podľa zákona nezapočítalo.""",
            f"""Od januára do konca júna {until.year} si od banky požičalo ďalších {eur_m(budget["loans_received"], 1)} a bankám splatilo {eur_m(budget["principal_paid"] - typed_budget["housing_fund_paid"], 1)}. Štátnemu fondu rozvoja bývania splatilo {eur_k(typed_budget["housing_fund_paid"])}, tie dlh podľa zákona neznižujú. Dlh podľa zákona k {day(until)} dosiahol <strong>{eur_m(typed_budget["debt"], 1)}</strong>, teda {fmt_pct(typed_budget["debt_pct"], 2)} bežných príjmov roka {last["year"]} ({docs["budget_2026"]}, s. 4).""",
        ],
        "debt_note": f"""Najviac peňazí na účtoch od roku {first["year"]} malo mesto na konci roka {peak_cash["year"]} ({eur_m(peak_cash["cash"], 1)}). Na úveroch zo Štátneho fondu rozvoja bývania malo na konci roka {account["year"]} splatiť ešte {eur_m(account["housing_fund_loans"], 1)}. Úver z Environmentálneho fondu použilo na obnovu verejného osvetlenia a zatiaľ ho nezačalo splácať ({docs["controller_2025"]}, s. 10 a 11). V záverečnom účte uvádza aj celkový dlh {eur_m(account["total_liabilities"], 1)}. Počíta doň všetky svoje záväzky, teda aj úvery z oboch fondov a neuhradené faktúry ({docs["account_2025"]}, s. 5).""",
        "limits_text": f"""Dlh sa podľa zákona porovnáva s bežnými príjmami za predchádzajúci rok. Od 50 % musí mesto prijať opatrenia na jeho zníženie, nad 60 % si už nesmie požičať. V rokoch {c.limits[0]["year"]} až {legal["year"]} bol podiel najvyšší v roku {peak_ratio["year"]} ({fmt_pct(peak_ratio["debt_pct"], 2)}), naposledy to bolo <strong>{fmt_pct(legal["debt_pct"], 2)}</strong>.""",
        "limits_note": f"""Podiel vypočítalo mesto podľa § 17 zákona č. 583/2004 Z. z. Zdroj: {docs["controller_2025"]} (s. 11), za staršie roky {docs["archive"]}, {docs["notes_2014"]} (s. 24) a {docs["notes_2020"]} (s. 31). Od roku 2014 sa do dlhu počítajú aj investičné dodávateľské úvery, dovtedy to boli len bankové úvery ({docs["account_2014"]}, s. 5). Podiel za rok 2021 mesto zaokrúhlilo na jedno desatinné miesto. Do bežných príjmov patria aj štátne peniaze na školy, takže keď ich štát zvýši, podiel dlhu klesne.""",
        "peers_text": f"""Trenčín dlhoval bankám {fmt_pct(c.own_peer["debt_pct"], 1)} svojich ročných výnosov. Z ôsmich krajských miest je to {PLACES[c.peer_rank - 1]}najvyšší podiel. Úvery z Environmentálneho fondu a zo Štátneho fondu rozvoja bývania v tejto sume nie sú.""",
        "invest_text": [
            f"""V rokoch {wave[0]["year"]} až {last["year"]} minulo mesto na investície (v rozpočte sú to kapitálové výdavky) <strong>{eur_m(invested, 1)}</strong>. Na investičných grantoch dostalo {eur_m(grants, 1)}. Dlh bol na konci roka {last["year"]} o <strong>{eur_m(abs(change), 1)}</strong> {"vyšší" if change >= 0 else "nižší"} ako na konci roka {first["year"]}.""",
            f"""Len v roku {account["year"]} minulo na investície {eur_m(now["capital_expenses"], 1)}. Rekonštrukcia zimného štadióna z toho stála {eur_m(account["stadium"], 1)} a revitalizácia Hviezdoslavovej ulice {eur_m(account["hviezdoslavova"], 1)} ({docs["account_2025"]}, s. 11 a 12). Podľa Najvyššieho kontrolného úradu súviseli investície mesta v roku 2025 najmä s prípravou na Európske hlavné mesto kultúry 2026 ({docs["audit_office"]}, s. 6).""",
            f"""Bežný rozpočet, z ktorého mesto platí prevádzku, skončil v roku {result["year"]} s prebytkom {eur_m(result["current"], 1)}. {current_sentence}""",
        ],
        "result_text": f"""Bežný a kapitálový rozpočet spolu skončili v roku {result["year"]} <strong>{ended(result)}</strong>, o rok skôr {ended(result_before)}. Mesto v roku {account["year"]} okrem úverov použilo {eur_m(account["reserve_fund_used"], 1)} z rezervného fondu a {eur_m(account["previous_years_money"], 1)} z peňazí, ktoré nevyčerpalo v predchádzajúcich rokoch.""",
        "result_note": f"""Prijaté úvery, splátky a iné finančné operácie v grafe nie sú. Zdroj: {docs["account_2025"]} (s. 8 a 9), {docs["controller_2025"]} (s. 10) a {docs["archive"]}.""",
        "accounts_text": [
            f"""Rok {last["year"]} uzavrelo mesto v účtovníctve <strong>{profit(last)}</strong>, rok {prev["year"]} {profit(prev)}. Ročné výnosy od roku {first["year"]} narástli z {eur_m(first["rev_net"], 1)} na {eur_m(last["rev_net"], 1)}, náklady z {eur_m(first["exp_net"], 1)} na {eur_m(last["exp_net"], 1)}.""",
            f"""V roku {account["year"]} boli výnosy o {eur_m(prev["rev_net"] - last["rev_net"], 1)} nižšie ako o rok skôr. Výnosy z predaja majetku klesli takmer o {eur_m(-account["sold_property_change"], 1)}, pretože v roku {prev["year"]} mesto predalo vodohospodársky majetok Trenčianskym vodárňam a kanalizáciám ({docs["notes_2025"]}, s. 23).""",
        ],
        "sources_text": f"""Dane tvoria {pct(last["tax_revenues"], last["rev_net"], 0)} výnosov mesta. Transfery mestským organizáciám, školám, dopravcovi MHD a ďalším príjemcom tvoria {pct(last["transfers_exp"], last["exp_net"], 0)} nákladov, mzdy a odvody zamestnancov mesta {pct(last["personnel"], last["exp_net"], 0)}. Na bežné výdavky mestskej hromadnej dopravy išlo {eur_m(account["public_transport"], 1)} ({docs["account_2025"]}, s. 11).""",
        "revenues": {**REVENUES, "other_rev": ("Ostatné výnosy", "služby, parkovanie, nájomné, pokuty, predaj majetku")},
        "taxes_text": [
            f"""Podiel na dani z príjmov posiela mestu štát. Daň z nehnuteľností si mesto určuje a vyberá samo. Koncom roka 2019 zvýšilo jej sadzby prvýkrát od roku 2011 ({docs["account_2020"]}, s. 13). V roku 2019 z nej malo {eur_m(history_by_year[2019]["property_tax"], 1)}, o rok neskôr {eur_m(history_by_year[2020]["property_tax"], 1)} a v roku {last["year"]} už {eur_m(now["property_tax"], 1)}.""",
            f"""Z dane z príjmov dostalo mesto v roku {last["year"]} o {eur_m(before["income_tax"] - now["income_tax"], 1)} menej ako o rok skôr. Hlavný kontrolór to vysvetľuje najmä zmenou financovania materských škôl ({docs["controller_2025"]}, s. 7). Do konca roka 2024 ich mesto platilo z podielu na tejto dani, od januára 2025 na ne dostáva štátnu dotáciu ({docs["account_2025"]}, s. 10).""",
        ],
        "taxes_note": f"""Ide o peniaze, ktoré mesto a jeho rozpočtové organizácie v danom roku naozaj prijali a zaplatili. Kapitálové granty zahŕňajú dotácie, príspevky z fondov EÚ aj dary na investície. Zdroj: {docs["account_2025"]} (s. 9 až 11) a {docs["archive"]}.""",
        "budget_text": f"""Na investície si mesto na rok {budget["year"]} schválilo {eur_m(cap["approved"], 1)} a do konca júna túto sumu {"znížilo" if cap["amended"] < cap["approved"] else "zvýšilo"} na {eur_m(cap["amended"], 1)}. Do {day(until)} minulo {eur_m(cap["executed"], 1)}, teda {fmt_pct(cap["pct"], 1)}. V rozpočte sú aj príjmy a výdavky 14 rozpočtových organizácií mesta, najmä škôl.""",
        "programs_text": f"""Najviac peňazí išlo na program {escape(top_program["name"])} ({eur_m(top_program["executed"], 1)}), do ktorého patria aj štátne peniaze pre školy. V každej sume sú bežné aj kapitálové výdavky, investície uvádzame pod ňou aj samostatne.""",
        "items_text": f"""Z kapitálových výdavkov do {day(until)} pripadlo {pct(top_cap["capital"]["executed"], cap["executed"], 0)} na program {escape(top_cap["name"])}. Prestavba starého železničného mosta na most Fiesta pre peších a cyklistov, ktorá patrí do programu Šport a oddych, stála v prvom polroku {eur_m(typed_budget["fiesta"], 1)} ({docs["budget_2026"]}, s. 98). V tabuľke je osem programov, ktoré do konca júna minuli na investície najviac. Chýbajú v nej programy {small_names}, ktoré na ne minuli spolu {eur_k(sum(p["capital"]["executed"] for p in small))}, a programy, ktoré na investície neminuli nič.""",
        "budget_note": f"""Percentá ukazujú, akú časť upraveného rozpočtu mesto už prijalo alebo minulo. Mesto v správe uvádza, že väčšinu príjmov z grantov na investície očakáva v druhom polroku a vtedy bude pokračovať aj čerpanie kapitálových výdavkov (s. 3 a 4). Zdroj: {docs["budget_2026"]} (s. 4), {docs["budget_2026_tables"]} a {docs["budget_2026_approved"]}.""",
        "watch_heading": "Mzdy, pokuty, parkovanie a rezervný fond",
        "watch_note": f"""Pokuty a parkovanie: {docs["account_2025"]} (s. 26 a 27). Dlhy voči mestu po splatnosti: {docs["controller_2025"]} (s. 10) a {docs["notes_2024"]} (s. 16). Inflácia: harmonizovaný index spotrebiteľských cien, Eurostat.""",
        "cards": [
            (
                f"""Osobné náklady mesta ({last["year"]})""",
                eur_m(last["personnel"], 1),
                f"""O rok skôr {eur_m(prev["personnel"], 1)}. Spolu s mestskými školami, ostatnými rozpočtovými organizáciami a parkovacou spoločnosťou {eur_m(kons_last["personnel"], 1)}.""",
            ),
            (
                f"""Vybrané pokuty a penále ({last["year"]})""",
                eur_k(c.fines[last["year"]]),
                f"""O rok skôr {eur_k(c.fines[prev["year"]])}. Patria sem pokuty mestskej polície, zmluvné pokuty aj pokuty za priestupky.""",
            ),
            (
                f"""Príjmy z parkovania ({account["year"]})""",
                eur_m(account["parking"], 1),
                f"""O rok skôr {eur_m(account["parking_previous"], 1)}. Pokuty v tejto sume nie sú.""",
            ),
            (
                f"""Neuhradené faktúry od dodávateľov ({last["year"]})""",
                eur_m(last["suppliers_payable"], 1),
                f"""O rok skôr {eur_m(prev["suppliers_payable"], 1)}. Mesto to vysvetľuje faktúrami za investície, ktoré dostalo koncom roka ({docs["account_2025"]}, s. 5). Po splatnosti boli tri faktúry za {eur(account["overdue_payables"])} ({docs["notes_2025"]}, s. 18).""",
            ),
            (
                f"""Dlhy voči mestu po splatnosti ({account["year"]})""",
                eur_m(account["overdue_receivables"], 1),
                f"""O rok skôr {eur_m(account["overdue_receivables_previous"], 1)}. Na dlhy, pri ktorých je zaplatenie neisté, má mesto vytvorené opravné položky {eur_m(account["receivables_allowance"], 1)}.""",
            ),
            (
                f"""Rezervný fond na konci roka {account["year"]}""",
                eur_m(account["reserve_fund_end"], 1),
                f"""Na začiatku roka v ňom bolo {eur_m(account["reserve_fund_start"], 1)}. Mesto doň vložilo {eur_m(account["reserve_fund_added"], 1)} z výsledku roka {prev["year"]} a použilo z neho {eur_m(account["reserve_fund_used"], 1)}. Z toho {eur_m(account["court_ruling"], 1)} zaplatilo po rozsudku v súdnom spore, zvyšok dalo na investície a splátky úverov ({docs["account_2025"]}, s. 8).""",
            ),
        ],
        "companies_text": f"""V tabuľke sú dve firmy, parkovacia spoločnosť a vodárne, a tri rozpočtové organizácie mesta. Tie sa starajú o cesty, zeleň a športoviská, poskytujú sociálne služby a prevádzkujú materské školy. Príspevkové organizácie mesto nemá ({docs["notes_2025"]}, s. 2). {loss_sentence} Z dvoch firiem v tabuľke majú bankové úvery len Trenčianske vodárne a kanalizácie ({eur_m(water["bank_loans"], 1)}). Sumy platia za celú firmu, aj keď mesto vlastní len jej časť.""",
        "group_text": f"""Mesto zostavuje aj konsolidovanú závierku. Spočítava v nej svoje účty s účtami rozpočtových organizácií a parkovacej spoločnosti. Z vodární v nej je len hodnota podielu mesta. {group_loans} Majetok v konsolidovanej závierke mal na konci roka {last["year"]} hodnotu <strong>{eur_m(kons_last["assets"], 1)}</strong>.""",
        "group_note": f"""Úvery Trenčianskych vodární a kanalizácií v konsolidovanej závierke nie sú ({docs["group_2025"]}, s. 5). V tabuľke firiem a organizácií nie je ďalších 11 rozpočtových organizácií (školy a centrum voľného času) ani Kreatívny inštitút Trenčín, ktorý mesto zriadilo spolu s krajom. Chýbajú v nej aj firmy s menším podielom mesta: Integrovaná doprava Žilinského kraja (15 %) a AS Trenčín (10 %). Zdroj podielov: {docs["notes_2025"]} (s. 2, 12 a 13) a {docs["group_2025"]} (s. 2). Po kliknutí na názov sa otvoria závierky v RÚZ.""",
        "method": [
            f"""<strong>Účtovná závierka a rozpočet.</strong> Výnosy, náklady, úvery a majetok sú zo závierok samotného mesta v <a href="{REGISTER}">Registri účtovných závierok MF SR</a>. Účtovníci ich priraďujú k roku, s ktorým súvisia, aj keď sa platilo inokedy. Príjmy, výdavky, dane a investície sú zo záverečných účtov. V nich sú peniaze, ktoré mesto a jeho rozpočtové organizácie naozaj prijali a zaplatili, vo všetkých rokoch vrátane štátnych peňazí pre školy. Čísla z týchto dvoch zdrojov sa preto nedajú priamo porovnávať.""",
            f"""<strong>Dlh.</strong> Uvádzame dlh podľa zákona, ako ho každý rok vyčíslilo mesto. Sumu za každý rok sme porovnali so súvahou. V roku 2014 k dlhu patrili aj investičné dodávateľské úvery za {eur_m(other_loans[2014], 1)}, ktoré v súvahe vtedy neboli medzi bankovými úvermi ({docs["notes_2014"]}, s. 24). V roku 2018 mesto započítalo aj úver zo Štátneho fondu rozvoja bývania na 26 bytov ({eur_m(other_loans[2018], 1)}), pretože byty ešte neboli obsadené ({docs["account_2018"]}, s. 5). V rokoch 2020 až 2022 je v dlhu návratná výpomoc od štátu {eur_m(c.by_year[2020]["state_loans"], 1)}. V ostatných rokoch sa dlh rovná bankovým úverom, v roku 2025 s rozdielom menším ako 8 €.""",
            """<strong>Pokuty.</strong> Počítame len peniaze, ktoré samotné mesto prijalo z uhradených pokút a penále (rozpočtová položka 222), bez jeho rozpočtových organizácií.""",
            f"""<strong>Dlh na obyvateľa.</strong> Dlh k 31. decembru delíme počtom obyvateľov s trvalým pobytom k rovnakému dňu podľa Štatistického úradu ({docs["residents"]}). Po sčítaní v roku 2021 sa počet obyvateľov znížil z {residents(2020)} na {residents(2021)}, takže údaje spred sčítania a po ňom sa nedajú presne porovnať.""",
        ],
        "sources": f"""<a href="{REGISTER}">Register účtovných závierok MF SR (Trenčín, IČO 00312037, a mestské organizácie)</a> a {docs["archive"]}""",
    }
