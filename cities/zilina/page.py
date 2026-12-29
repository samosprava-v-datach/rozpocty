"""Settings and own sentences of the page about Žilina."""

from html import escape

from common.charts import day, eur, eur_k, eur_m, fmt_pct, pct
from common.city import City
from common.texts import RUZ_ENTITY_URL

CITY = City(
    slug="zilina",
    name="Žilina",
    genitive="Žiliny",
    ico="00321796",
    ruz_id=6534,
    fines_name="Vybrané pokuty a penále",
    fines_in_thousands=True,
)
REGISTER = RUZ_ENTITY_URL.format(CITY.ruz_id)
PLACES = ("", "druhý ", "tretí ", "štvrtý ", "piaty ", "šiesty ", "siedmy ", "ôsmy ")


def texts(c) -> dict:
    first, last, prev, account, budget, docs, until = c.first, c.last, c.prev, c.account, c.budget, c.docs, c.until
    legal, indiv, by_year, history_by_year = c.legal, c.indiv, c.by_year, c.history_by_year
    typed_budget, statutory = c.official["budget"], {r["year"]: r for r in c.official["statutory_debt"]["rows"]}
    latest = typed_budget["debt_latest"]
    latest_day = day(type(until).fromisoformat(latest["date"]))
    kons_last = c.kons_by_year[last["year"]]
    entities = {e["name"]: e for e in c.entities}
    transport = entities["Dopravný podnik mesta Žiliny, s. r. o."]
    sport = entities["Správa športových zariadení mesta Žilina, s. r. o."]
    min_int = min(indiv, key=lambda r: r["interest_exp"])
    max_int = max(indiv, key=lambda r: r["interest_exp"])
    peak_cash = max(indiv, key=lambda r: r["cash"])
    min_debt = min(indiv, key=lambda r: r["debt"])
    peak_ratio = max(c.limits, key=lambda r: r["debt_pct"])
    min_ratio = min(c.limits, key=lambda r: r["debt_pct"])
    legal_rank = sorted((p["legal_pct"] for p in c.peers), reverse=True).index(c.own_peer["legal_pct"])
    wave = indiv[1:]
    invested = sum(history_by_year[r["year"]]["capital_expenses"] for r in wave)
    grants = sum(history_by_year[r["year"]]["capital_grants"] for r in wave)
    result, before = c.results[-1], c.results[-2]
    ended = lambda r: f"{'so schodkom' if r['result'] < 0 else 's prebytkom'} {eur_m(abs(r['result']), 1)}"
    best_current = max(c.results, key=lambda r: r["current"])
    tax_last, tax_before = history_by_year[last["year"]], history_by_year[prev["year"]]
    top_program = budget["programs"][0]
    top_caps = budget["capital_items"][:2]
    in_loss = sorted((e for e in c.entities if e["net_result"] < 0), key=lambda e: e["net_result"])
    losses = [f"{escape(e['name'])} ({eur_k(-e['net_result'])})" for e in in_loss]
    borrowers = sorted((e for e in c.entities if e["bank_loans"] > 0), key=lambda e: -e["bank_loans"])
    borrower_text = [f"{escape(e['name'])} ({eur_m(e['bank_loans'], 1)})" for e in borrowers]
    account_urls = [(r["year"], escape(c.official["documents"][f"account_{r['year']}"]["url"])) for r in indiv]
    accounts = ", ".join(f"<a href=\"{url}\" target=\"_blank\" rel=\"noopener\">{year}</a>" for year, url in account_urls)
    # Revenues outside of the budget that the city added to the current revenues of 2015 to 2017
    outside = [statutory[y]["base"] - history_by_year[y - 1]["current_revenues"] for y in range(2016, 2019)]
    group_higher = [y for y, r in by_year.items() if c.kons_by_year[y]["assets"] > r["assets"]]
    group_lower = [y for y in by_year if y not in group_higher]
    people = lambda year: f"{by_year[year]['residents']:,}".replace(",", "\u00a0")
    return {
        "description": "Koľko Žilina dlhuje, koľko investuje, odkiaľ má peniaze a ako hospodária mestské firmy. Údaje sú z oficiálnych zdrojov.",
        "lead": f"""Na konci roka {last["year"]} dlhovala Žilina <strong>{eur_m(last["debt"], 1)}</strong> ({eur(last["debt_per_capita"])} na obyvateľa s trvalým pobytom). O rok skôr to bolo {eur_m(prev["debt"], 1)}, na konci roka {first["year"]} {eur_m(first["debt"], 1)}. Ceny na Slovensku od roku {first["year"]} vzrástli o {fmt_pct(c.price_growth * 100, 0)}. Dlh smie podľa zákona tvoriť najviac 60 % bežných príjmov predchádzajúceho roka. V roku {legal["year"]} tvoril <strong>{fmt_pct(legal["debt_pct"], 2)}</strong>.""",
        "figures": [
            (f"""dlh mesta na konci roka {last["year"]} ({eur(last["debt_per_capita"])} na obyvateľa)""", eur_m(last["debt"], 1)),
            (f"""peniaze na bankových účtoch mesta na konci roka {last["year"]} (o rok skôr {eur_m(prev["cash"], 1)})""", eur_m(last["cash"], 1)),
            (f"""bankové úvery mesta a firiem, ktoré ovláda, na konci roka {last["year"]}""", eur_m(kons_last["bank_loans"], 1)),
        ],
        "intro_note": f"""Údaje sú z účtovných závierok mesta a mestských organizácií za roky {first["year"]} až {last["year"]}, ktoré zverejňuje ministerstvo financií v Registri účtovných závierok (RÚZ), a zo záverečných účtov a ďalších dokumentov mesta. Osobné údaje na stránke nie sú.""",
        "debt_text": [
            f"""V roku {account["year"]} si mesto od bánk požičalo {eur_m(account["loans_received"], 1)} a na istinách bankových úverov a dodávateľského úveru na opravu ciest splatilo {eur_m(account["principal_paid"], 1)}. Úroky ho stáli <strong>{eur_k(last["interest_exp"])}</strong>. Od roku {first["year"]} boli najvyššie v roku {max_int["year"]} ({eur_k(max_int["interest_exp"])}) a najnižšie v roku {min_int["year"]} ({eur_k(min_int["interest_exp"])}). Dlh bol za rovnaké obdobie najnižší na konci roka {min_debt["year"]} ({eur_m(min_debt["debt"], 1)}).""",
            f"""Od 1. januára do {day(until)} si mesto od bánk požičalo ešte {eur_m(budget["loans_received"], 1)} a na istinách bankových úverov a dodávateľského úveru splatilo {eur_m(budget["principal_paid"], 1)}. Dlh dosiahol {eur_m(typed_budget["debt"], 1)} ({docs["budget_2026"]}, s. 175). K {latest_day} to už bolo <strong>{eur_m(latest["debt"], 1)}</strong>, teda {fmt_pct(latest["debt_pct"], 1)} bežných príjmov roka {last["year"]} ({docs["controller_2026"]}, s. 3).""",
        ],
        "debt_note": f"""V rokoch 2014 a 2015 patrilo k dlhu aj {eur_m(by_year[2014]["state_loans"], 1)} návratnej výpomoci od štátu, ktorá súvisela s výstavbou obytného súboru Krasňany. Výška výpomoci sa v roku 2016 znížila na {eur_m(account["state_aid_repaid"], 1)}. Za rovnakú sumu mesto obytný súbor predalo a výpomoc celú splatilo ({docs["account_2016"]}, s. 12, 40 a 170). Ďalšiu výpomoc, {eur_m(account["state_aid_forgiven"], 1)} za výpadok dane z príjmov v roku 2020, štát v roku 2023 zmenil na nenávratnú ({docs["loans_2026"]}, s. 5 v PDF). Od roku {first["year"]} malo mesto najviac peňazí na účtoch na konci roka {peak_cash["year"]} ({eur_m(peak_cash["cash"], 1)}).""",
        "limits_text": f"""Dlh sa podľa zákona porovnáva s bežnými príjmami za predchádzajúci rok. Keď dosiahne 50 %, mesto musí prijať opatrenia na jeho zníženie. Nad 60 % si už nesmie požičať. V roku {legal["year"]} tvoril dlh <strong>{fmt_pct(legal["debt_pct"], 2)}</strong> týchto príjmov. Od roku {c.limits[0]["year"]} bol podiel najvyšší v roku {peak_ratio["year"]} ({fmt_pct(peak_ratio["debt_pct"], 2)}) a najnižší v roku {min_ratio["year"]} ({fmt_pct(min_ratio["debt_pct"], 2)}).""",
        "limits_note": [
            f"""Podiely za všetky roky okrem 2016 a 2017 vypočítalo mesto podľa § 17 zákona č. 583/2004 Z. z. Zdroj: {docs["account_2025"]} (s. 224), staršie roky v záverečných účtoch, na ktoré odkazujeme dolu na stránke. Za roky 2014 a 2015 mesto uviedlo dva podiely, tu je ten, ktorý zahŕňa aj výpomoc od štátu. Do bežných príjmov patria aj štátne peniaze na školy.""",
            f"""Podiely za roky 2016 a 2017 sme vypočítali my. Mesto vtedy do dlhu nezapočítalo dodávateľský úver na opravu ciest ({eur_m(statutory[2016]["supplier_loan"], 1)} a {eur_m(statutory[2017]["supplier_loan"], 1)}) a uviedlo {fmt_pct(statutory[2016]["published_pct"], 2)} a {fmt_pct(statutory[2017]["published_pct"], 2)}. Ministerstvo financií mestu vo februári 2019 odpovedalo, že tento úver do dlhu patrí ({docs["controller_2018"]}, s. 16). Od roku 2018 ho mesto započítava.""",
        ],
        "peers_text": f"""Žilina dlhovala bankám {fmt_pct(c.own_peer["debt_pct"], 1)} svojich ročných výnosov. Je to {PLACES[c.peer_rank - 1]}najvyšší podiel z ôsmich krajských miest. Podľa zákonného ukazovateľa mala {PLACES[legal_rank]}najvyšší podiel ({docs["audit_2026"]}, tabuľka č. 4).""",
        "peers_note": f"""Percentá v grafe sme vypočítali z účtovných závierok miest v RÚZ, bez rezerv a opravných položiek vo výnosoch. Zákonný ukazovateľ je iný, lebo sa počíta z bežných príjmov predchádzajúceho roka. Dlh Žiliny v závierke je o {eur_k(-statutory[last["year"]]["other_loans"])} vyšší ako dlh podľa zákona, lebo obsahuje aj nahromadené úroky. Bratislava a Košice odovzdávajú časť daní mestským častiam, ktorých výnosy ani dlhy v grafe nie sú. S ostatnými mestami sa tak dajú porovnať iba približne.""",
        "invest_text": [
            f"""V rokoch {wave[0]["year"]} až {last["year"]} minulo mesto na investície (v rozpočte sú to kapitálové výdavky) <strong>{eur_m(invested, 1)}</strong>. Z tuzemských kapitálových grantov dostalo {eur_m(grants, 1)}. Na konci roka {last["year"]} bol dlh o {eur_m(first["debt"] - last["debt"], 1)} nižší ako na konci roka {first["year"]}. V dlhu na konci roka {first["year"]} bola aj návratná výpomoc od štátu {eur_m(first["state_loans"], 1)}. V roku 2016 sa znížila na {eur_m(account["state_aid_repaid"], 1)} a mesto ju celú splatilo. Dlh bez tejto výpomoci stúpol z {eur_m(first["bank_loans"], 1)} na {eur_m(last["debt"], 1)}. Od roku 2016 je v ňom aj dodávateľský úver na opravu ciest.""",
            f"""Bežný rozpočet, z ktorého mesto platí prevádzku, bol od roku {c.results[0]["year"]} v prebytku každý rok. V roku {result["year"]} v ňom zostalo {eur_m(result["current"], 1)}, za celé obdobie najviac v roku {best_current["year"]} ({eur_m(best_current["current"], 1)}).""",
        ],
        "result_text": f"""Bežný a kapitálový rozpočet spolu skončili v roku {result["year"]} <strong>{ended(result)}</strong>, o rok skôr {ended(before)}. Investície mesto okrem prebytku bežného rozpočtu platilo z úverov a zo svojich fondov ({docs["account_2025"]}, s. 248 a 249).""",
        "result_note": f"""Prijaté úvery, splátky a iné finančné operácie v grafe nie sú. Vysoký prebytok v roku 2016 ovplyvnil predaj obytného súboru Krasňany za {eur_m(account["state_aid_repaid"], 1)}. Zdroj: tabuľka „Sumarizácia príjmov a výdavkov“ v záverečných účtoch, za rok {last["year"]} na s. 206.""",
        "sources_text": f"""Dane tvoria {pct(last["tax_revenues"], last["rev_net"], 0)} výnosov mesta. Transfery mestským organizáciám, školám a dopravnému podniku tvoria {pct(last["transfers_exp"], last["exp_net"], 0)} nákladov, mzdy a odvody zamestnancov mesta {pct(last["personnel"], last["exp_net"], 0)}. Na prevádzku hromadnej dopravy dalo mesto dopravnému podniku v roku {account["year"]} preddavok {eur_m(account["transport_subsidy"], 1)} ({docs["account_2025"]}, s. 93).""",
        "taxes_text": [
            f"""Podiel na dani z príjmov posiela mestu štát. Daň z nehnuteľností si mesto určuje a vyberá samo. V roku 2023 z nej malo {eur_m(history_by_year[2023]["property_tax"], 1)}, o rok neskôr {eur_m(history_by_year[2024]["property_tax"], 1)}.""",
            f"""V roku {last["year"]} dostala Žilina z dane z príjmov o {eur_m(tax_before["income_tax"] - tax_last["income_tax"], 1)} menej ako o rok skôr. Podiel miest a obcí na tejto dani klesol zo {fmt_pct(account["income_tax_share_previous"], 0)} na {fmt_pct(account["income_tax_share"], 1)}. Najvyšší kontrolný úrad to vysvetľuje prechodom financovania materských škôl na štát a konsolidáciou verejných financií ({docs["audit_2026"]}, s. 4 v PDF). Bežné transfery, ktoré mesto dostáva najmä od štátu, zároveň stúpli z {eur_m(account["public_transfers_previous"], 1)} na {eur_m(account["public_transfers"], 1)}.""",
        ],
        "taxes_note": f"""V grafe a tabuľke sú peniaze, ktoré mesto a jeho rozpočtové organizácie v danom roku prijali a zaplatili. Kapitálové granty sú tuzemské (položka 320), zahraničné v nich nie sú. Zdroj: záverečné účty mesta, za rok {last["year"]} s. 21 až 23 a 206. Kapitálové granty za roky 2015 a 2016: {docs["controller_2015"]} (s. 6) a {docs["controller_2016"]} (s. 7).""",
        "budget_text": [
            f"""Rozpočet zahŕňa aj mestské školy, zariadenie pre seniorov Úsmev a Útvar hlavného architekta. Na investície si mesto na rok {budget["year"]} schválilo {eur_m(budget["expenses"]["capital"]["approved"], 1)} a do konca júna túto sumu {"znížilo" if budget["expenses"]["capital"]["amended"] < budget["expenses"]["capital"]["approved"] else "zvýšilo"} na {eur_m(budget["expenses"]["capital"]["amended"], 1)}. Do {day(until)} minulo {eur_m(budget["expenses"]["capital"]["executed"], 1)} ({fmt_pct(budget["expenses"]["capital"]["pct"], 1)}).""",
        ],
        "programs_text": f"""Najviac peňazí išlo na program {escape(top_program["name"])} ({eur_m(top_program["executed"], 1)}), do ktorého patria aj štátne peniaze pre školy. V každej sume sú bežné aj kapitálové výdavky bez finančných operácií, samotné investície uvádzame pod ňou.""",
        "items_text": f"""V tabuľke je osem programov, ktoré na investície minuli najviac. Z investícií do {day(until)} pripadla najväčšia časť na programy {escape(top_caps[0]["name"])} ({eur_m(top_caps[0]["executed"], 1)}) a {escape(top_caps[1]["name"])} ({eur_m(top_caps[1]["executed"], 1)}). V programe Podporná činnosť je aj kúpa nehnuteľností od Žilinských komunikácií za {eur_m(typed_budget["property_purchase"], 2)} ({docs["budget_2026"]}, s. 50).""",
        "budget_note": f"""Percentá ukazujú, akú časť upraveného rozpočtu mesto už prijalo alebo minulo. Zdroj: {docs["budget_2026"]} (s. 157, 158 a 174). Novšiu správu o plnení rozpočtu sme na stránke mesta v decembri 2026 nenašli.""",
        "watch_heading": "Mzdy, pokuty, záväzky a rezervný fond",
        "cards": [
            (
                f"""Osobné náklady mesta ({last["year"]})""",
                eur_m(last["personnel"], 1),
                f"""O rok skôr {eur_m(prev["personnel"], 1)}. S mestskými školami, organizáciami a firmami spolu {eur_m(kons_last["personnel"], 1)}.""",
            ),
            (
                f"""Vybrané pokuty a penále ({last["year"]})""",
                eur_k(c.fines[last["year"]]),
                f"""O rok skôr {eur_k(c.fines[prev["year"]])}. Za porušenie pravidiel parkovania to bolo {eur_k(account["parking_fines"])}.""",
            ),
            (
                f"""Príjmy z parkovného ({account["year"]})""",
                eur_m(account["parking"], 1),
                f"""O rok skôr {eur_m(account["parking_previous"], 1)}. Mesto spravuje parkovanie od júna 2023. Pokuty v tejto sume nie sú.""",
            ),
            (
                f"""Neuhradené faktúry od dodávateľov ({last["year"]})""",
                eur_m(last["suppliers_payable"], 1),
                f"""O rok skôr {eur_m(prev["suppliers_payable"], 1)}. Po splatnosti bolo {eur_k(account["overdue_payables"])}, o rok skôr {eur_k(account["overdue_payables_previous"])}.""",
            ),
            (
                f"""Dlhy voči mestu po splatnosti ({account["year"]})""",
                eur_m(account["overdue_receivables"], 1),
                f"""O rok skôr {eur_m(account["overdue_receivables_previous"], 1)}. Suma je pred odpočítaním opravných položiek, bez rozpočtových organizácií.""",
            ),
            (
                f"""Rezervný fond na konci roka {account["year"]}""",
                eur_m(account["reserve_fund_end"], 1),
                f"""Na začiatku roka v ňom bolo {eur_m(account["reserve_fund_start"], 1)}.""",
            ),
        ],
        "watch_note": f"""Pokuty a parkovné: {docs["account_2025"]} (s. 10). Pohľadávky a záväzky po splatnosti: s. 242 a 244 toho istého dokumentu. Rezervný fond: s. 246. Údaje o rok skôr: {docs["account_2024"]} (s. 10, 22, 236 a 238). Inflácia: harmonizovaný index spotrebiteľských cien, Eurostat.""",
        "companies_text": f"""V tabuľke sú všetky firmy, v ktorých malo mesto na konci roka {last["year"]} podiel, obe príspevkové organizácie, zariadenie pre seniorov a Útvar hlavného architekta. V strate skončili {", ".join(losses[:-1])} a {losses[-1]}. Bankové úvery mali {", ".join(borrower_text[:-1])} a {borrower_text[-1]}. Sumy platia za celú firmu, aj keď mesto vlastní len jej časť.""",
        "group_text": f"""Mesto zostavuje aj konsolidovanú závierku, v ktorej je spolu so svojimi školami, organizáciami a firmami, ktoré ovláda. Na konci roka {last["year"]} mali spolu bankové úvery <strong>{eur_m(kons_last["bank_loans"], 1)}</strong>, z toho samotné mesto {eur_m(last["bank_loans"], 1)}, dopravný podnik {eur_m(transport["bank_loans"], 1)} a Správa športových zariadení {eur_m(sport["bank_loans"], 1)}. Ich majetok mal hodnotu <strong>{eur_m(kons_last["assets"], 1)}</strong>.""",
        "group_note": f"""Konsolidovaný majetok bol v rokoch {group_higher[0]} až {group_higher[-1]} vyšší ako majetok samotného mesta, od roku {group_lower[0]} je nižší. Do spoločnosti Žilina Invest vložilo mesto od roku 2004 spolu {eur_m(account["invested_in_zilina_invest"], 1)} ({docs["report_2025"]}, s. 129 v PDF). Úvery firiem sa do zákonného limitu dlhu mesta nerátajú. Ostatných {account["budget_organisations"] - 2} rozpočtových organizácií sú školy a školské zariadenia, v tabuľke nie sú. V apríli 2026 kúpili mestské Technické služby {fmt_pct(account["shares_bought"], 2)} akcií Žilinských komunikácií na úver {eur_m(account["shares_loan"], 1)}, ktorý v údajoch za rok 2025 ešte nie je. Zdroj podielov a kúpy: {docs["report_2025"]} (s. 88, 100, 127 a 168 v PDF). Po kliknutí na názov sa otvoria závierky v RÚZ.""",
        "method": [
            f"""<strong>Účtovná závierka a rozpočet.</strong> Výnosy, náklady, úvery a majetok sú zo závierok v <a href="{REGISTER}">Registri účtovných závierok MF SR</a>. Účtovníci ich priraďujú k roku, s ktorým súvisia, aj keď sa platilo inokedy. Týkajú sa samotného mesta bez škôl, ostatných organizácií a firiem. Príjmy, výdavky, dane a investície sú zo záverečných účtov. V nich sú peniaze, ktoré mesto a jeho rozpočtové organizácie prijali a zaplatili, vrátane štátnych peňazí pre školy. Čísla z týchto dvoch zdrojov sa preto nedajú priamo porovnávať.""",
            f"""<strong>Dlh.</strong> Uvádzame dlh podľa zákona: nesplatené istiny bankových úverov, dodávateľského úveru na opravu ciest (na konci roka {account["year"]} {eur_m(account["supplier_loan"], 1)}) a návratných výpomocí od štátu. Sumu za každý rok sme porovnali so súvahou a našli sme dva rozdiely. Súvaha má medzi bankovými úvermi aj nahromadené úroky, najviac {eur_k(max(-r["other_loans"] for y, r in statutory.items() if y != 2015))}. V roku 2015 v nej bol navyše krátkodobý úver {eur_m(statutory[2015]["prefinancing"], 1)} na predfinancovanie európskeho projektu, ktorý mesto do dlhu podľa zákona nezapočítalo.""",
            f"""<strong>Čo v dlhu nie je.</strong> Do dlhu podľa zákona sa nezapočítavajú úvery zo Štátneho fondu rozvoja bývania ({eur_m(account["housing_fund_loans"], 1)}) a z Environmentálneho fondu ({eur_m(account["environmental_fund_loans"], 1)}). Nie je v ňom ani {eur_m(account["ministry_claim"], 1)}, ktoré má mesto vrátiť ministerstvu hospodárstva. Úroky na tejto stránke sú účtovné náklady mesta a zahŕňajú aj úroky z úverov oboch fondov. Zdroj: {docs["account_2025"]} (s. 226, 227 a 244).""",
            f"""<strong>Bežné príjmy pri výpočte podielu.</strong> Pri výpočte podielov za roky 2014 a 2015 mesto k bežným príjmom z rozpočtu pripočítalo aj nerozpočtované peniaze ({eur_m(statutory[2014]["outside_budget"], 1)} a {eur_m(statutory[2015]["outside_budget"], 1)}). Zdroj: {docs["account_2014"]} (s. 209) a {docs["account_2015"]} (s. 213). Aj podiely za roky 2016 až 2018 vychádzajú z príjmov, ktoré sú o {eur_m(min(outside), 1)} až {eur_m(max(outside), 1)} vyššie ako bežné príjmy predchádzajúceho roka v tabuľke pod grafom v časti „Dve najväčšie dane“. Od roku 2019 mesto počíta s rovnakými príjmami, aké má v rozpočte.""",
            f"""<strong>Dlh na obyvateľa.</strong> Dlh k 31. decembru delíme počtom obyvateľov s trvalým pobytom k rovnakému dňu podľa Štatistického úradu ({docs["residents"]}). Po sčítaní v roku 2021 štatistici zvýšili počet obyvateľov z {people(2020)} na {people(2021)}, takže údaje pred sčítaním a po ňom sa nedajú presne porovnať.""",
        ],
        "sources": f"""<a href="{REGISTER}">Register účtovných závierok MF SR (Žilina, IČO {CITY.ico}, a mestské organizácie)</a>, dokumenty mesta uvedené pri údajoch a záverečné účty mesta za roky {accounts}""",
    }
