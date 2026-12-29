"""Settings and own sentences of the page about Banská Bystrica."""

from html import escape

from common.charts import day, eur, eur_k, eur_m, fmt_pct, pct
from common.city import City
from common.texts import RUZ_ENTITY_URL, expenses

CITY = City(
    slug="banska-bystrica",
    name="Banská Bystrica",
    genitive="Banskej Bystrice",
    ico="00313271",
    ruz_id=28450,
    without_provisions=True,
    fines_name="Príjmy z pokút a penále",
    fines_in_thousands=True,
)
REGISTER = RUZ_ENTITY_URL.format(CITY.ruz_id)
PLACES = ("", "druhý ", "tretí ", "štvrtý ", "piaty ", "šiesty ", "siedmy ", "ôsmy ")


def texts(c) -> dict:
    first, last, prev, account, budget, docs, until = c.first, c.last, c.prev, c.account, c.budget, c.docs, c.until
    history_by_year, indiv = c.history_by_year, c.indiv
    kons_last = c.kons_by_year[last["year"]]
    typed = {r["year"]: r for r in c.official["statutory_debt"]["rows"]}
    low = min(indiv, key=lambda r: r["debt"])
    growth = last["debt"] / low["debt"]
    min_int = min(indiv, key=lambda r: r["interest_exp"])
    peak_cash = max(indiv, key=lambda r: r["cash"])
    peak_ratio = max(c.limits, key=lambda r: r["debt_pct"])
    losses = [str(r["year"]) for r in indiv if r["net_result"] < 0]
    wave = indiv[1:]
    invested = sum(history_by_year[r["year"]]["capital_expenses"] for r in wave)
    grants = sum(history_by_year[r["year"]]["capital_grants"] for r in wave)
    change = last["debt"] - first["debt"]
    result, before = c.results[-1], c.results[-2]
    ended = lambda value: f"{'so schodkom' if value < 0 else 's prebytkom'} {eur_m(abs(value), 1)}"
    current_deficits = [r["year"] for r in c.results if r["current"] < 0]
    current_sentence = (
        f" V rokoch {c.results[0]['year']} až {before['year']} bol bežný rozpočet v prebytku."
        if current_deficits == [result["year"]]
        else ""
    )
    # The city counted these ratios from higher revenues than it shows in its own tables
    own_ratio = lambda year: typed[year]["debt"] / history_by_year[year - 1]["current_revenues"] * 100
    early = [r for r in indiv if r["year"] <= 2018]
    span = lambda field: f"{min(r[field] for r in early) / 1e6:.1f} až {max(r[field] for r in early) / 1e6:.1f}".replace(".", ",") + "\u00a0mil.\u00a0€"
    tax_last, tax_before = history_by_year[last["year"]], history_by_year[prev["year"]]
    cap = budget["expenses"]["capital"]
    top_program = budget["programs"][0]
    top_cap = max(budget["programs"], key=lambda p: p["capital"]["executed"])
    other_programs = sum(p["executed"] for p in budget["capital_items"][8:])
    in_loss = sorted((e for e in c.entities if e["net_result"] < 0), key=lambda e: e["net_result"])
    loss_text = " a ".join(f"{escape(e['name'])} ({eur_k(-e['net_result'])})" for e in in_loss)
    borrowers = sorted((e for e in c.entities if e["bank_loans"] > 0), key=lambda e: -e["bank_loans"])[:2]
    borrower_text = " a ".join(f"{escape(e['name'])} ({eur_m(e['bank_loans'], 1)})" for e in borrowers)
    mbb = next(e for e in c.entities if e["ico"] == "36039225")
    residents = lambda year: f"{history_by_year[year]['residents']:,}".replace(",", "\u00a0")
    return {
        "headline": (
            f"Dlh Banskej Bystrice sa od roku {low['year']} viac ako strojnásobil"
            if 3 < growth < 4
            else f"Dlh Banskej Bystrice v roku {last['year']}: {eur_m(last['debt'], 1)}"
        ),
        "lead": f"""Na konci roka {last["year"]} dlhovalo mesto <strong>{eur_m(last["debt"], 1)}</strong>, teda {eur(last["debt_per_capita"])} na každého obyvateľa s trvalým pobytom. Na konci roka {first["year"]} to bolo {eur_m(first["debt"], 1)}, odvtedy najmenej v roku {low["year"]} ({eur_m(low["debt"], 1)}). Ceny na Slovensku od roku {first["year"]} vzrástli o {fmt_pct(c.price_growth * 100, 0)}. Podľa zákona smie dlh dosiahnuť najviac 60 % bežných príjmov predchádzajúceho roka, Banská Bystrica bola v roku {c.legal["year"]} na <strong>{fmt_pct(c.legal["debt_pct"], 2)}</strong>.""",
        "figures": [
            (f"dlh mesta na konci roka {last['year']} ({eur(last['debt_per_capita'])} na obyvateľa)", eur_m(last["debt"], 1)),
            (f"peniaze na bankových účtoch mesta na konci roka {last['year']} (o rok skôr {eur_m(prev['cash'], 1)})", eur_m(last["cash"], 1)),
            (f"bankové úvery mesta a firiem, ktoré ovláda, na konci roka {last['year']}", eur_m(kons_last["bank_loans"], 1)),
        ],
        "intro_note": f"""Údaje sú z účtovných závierok mesta a mestských organizácií za roky {first["year"]} až {last["year"]}, ktoré zverejňuje ministerstvo financií v Registri účtovných závierok (RÚZ), zo záverečných účtov a výročnej správy mesta a z kontroly Najvyššieho kontrolného úradu (NKÚ). Osobné údaje na stránke nie sú.""",
        "debt_text": [
            f"""Do roka musí mesto splatiť {eur_m(last["short_term_loans"], 1)}, zvyšok ({eur_m(last["long_term_loans"], 1)}) neskôr. Úroky ho v roku {last["year"]} stáli <strong>{eur_k(last["interest_exp"])}</strong>, najmenej od roku {first["year"]} to bolo v roku {min_int["year"]} ({eur_k(min_int["interest_exp"])}). V roku {account["year"]} si požičalo {eur_m(account["loans_received"], 1)} a na istinách splatilo {eur_m(account["principal_paid"], 1)}. V tejto sume je aj {eur_k(account["housing_fund_loan_previous"] - account["housing_fund_loan"])} za úver zo Štátneho fondu rozvoja bývania, ktorý do dlhu podľa zákona nepatrí. Na konci roka mu z úverov zostalo na účte {eur_m(account["unused_loan"], 1)}, ktoré ešte nepoužilo ({docs["account_2025"]}, s. 8, 11 a 20, a {docs["audit_protocol"]}, s. 33).""",
            f"""Mesto malo na konci roka {account["year"]} podpísané aj dve úverové zmluvy, z ktorých ešte nečerpalo: s Európskou investičnou bankou do {eur_m(account["loan_limit_eib"], 1)} a s ČSOB do {eur_m(account["loan_limit_csob"], 1)}. Zastupiteľstvo v decembri {account["year"]} rozhodlo, že z prvého úveru môže mesto čerpať najviac {eur_m(account["loan_limit_eib_council"], 1)}. Zdroj: {docs["audit_protocol"]} (s. 32 a 34). Hlavný kontrolór v decembri {account["year"]} vypočítal, že po vyčerpaní oboch úverov v plnej výške podľa zmlúv by dlh dosiahol {eur_m(account["debt_with_undrawn_loans"], 1)}, teda {fmt_pct(account["debt_with_undrawn_loans_pct"], 2)} bežných príjmov roka {prev["year"]}. Vychádzal z dlhu na konci septembra {account["year"]} ({eur_m(account["debt_september"], 1)}) a pripočítal aj nový úver ČSOB ({eur_m(account["new_csob_loan"], 1)}), ktorý mesto čerpalo v decembri. Splátky za posledný štvrťrok v tejto sume odpočítané nie sú ({docs["controller_loan_2025"]}, s. 4 a 6).""",
            f"""Od januára do {day(until)} mesto prijalo z úverov {eur_k(budget["loans_received"])} ({docs["budget_2026"]}, tabuľková časť, s. 3). Výšku dlhu k tomuto dňu správa neuvádza.""",
        ],
        "debt_note": f"""Najviac peňazí na účtoch od roku {first["year"]} malo mesto na konci roka {peak_cash["year"]} ({eur_m(peak_cash["cash"], 1)}). Do dlhu sa podľa zákona nezapočítava úver zo Štátneho fondu rozvoja bývania ({eur_m(account["housing_fund_loan"], 1)}) ani úvery, ktorými mesto dočasne platí projekty z fondov EÚ ({eur_k(-typed[last["year"]]["other_loans"])}). Zdroj: {docs["account_2025"]} (s. 20).""",
        "limits_text": f"""Dlh sa podľa zákona porovnáva s bežnými príjmami za predchádzajúci rok. Od 50 % musí mesto prijať opatrenia na jeho zníženie, nad 60 % si už nesmie požičať. V roku {c.legal["year"]} dosiahol podiel <strong>{fmt_pct(c.legal["debt_pct"], 2)}</strong>. V rokoch {c.limits[0]["year"]} až {c.legal["year"]} bol najvyšší v roku {peak_ratio["year"]} ({fmt_pct(peak_ratio["debt_pct"], 2)}).""",
        "limits_note": f"""Podiel vypočítalo mesto podľa § 17 zákona č. 583/2004 Z. z. Zdroj: {docs["account_2025"]} (s. 20), staršie roky: {docs["archive"]} a {docs["archive_old"]}. Podiel 20,4 % za rok 2025 uvádza aj {docs["audit_report"]} (tabuľka č. 4). V rokoch 2017 a 2018 počítalo mesto s vyššími bežnými príjmami predchádzajúceho roka, ako uvádza v tabuľke plnenia rozpočtu, a rozdiel nevysvetlilo. Z príjmov v tabuľke vychádza {fmt_pct(own_ratio(2017), 2)} a {fmt_pct(own_ratio(2018), 2)} namiesto {fmt_pct(typed[2017]["debt_pct"], 2)} a {fmt_pct(typed[2018]["debt_pct"], 2)}. Za rok 2015 používame záverečný účet za rok 2015. O rok neskôr mesto uviedlo pre rok 2015 podiel {fmt_pct(account["debt_pct_2015_later"], 2)}, v ktorom je aj úver na predfinancovanie projektu z fondov EÚ.""",
        "peers_text": f"""Banská Bystrica dlhovala bankám {fmt_pct(c.own_peer["debt_pct"], 1)} svojich ročných výnosov, čo je {PLACES[c.peer_rank - 1]}najvyšší podiel z ôsmich krajských miest.""",
        "invest_text": [
            f"""V rokoch {wave[0]["year"]} až {last["year"]} minulo mesto na investície (v rozpočte sú to kapitálové výdavky) <strong>{eur_m(invested, 1)}</strong>. Na domácich investičných grantoch dostalo {eur_m(grants, 1)}. Dlh za ten čas {"narástol" if change >= 0 else "klesol"} o <strong>{eur_m(abs(change), 1)}</strong>.""",
            f"""Bežný rozpočet, z ktorého mesto platí prevádzku, skončil v roku {result["year"]} {ended(result["current"])}.{current_sentence} Schodok bežného rozpočtu mala v roku 2025 podľa NKÚ z krajských miest iba Banská Bystrica ({docs["audit_report"]}, s. 4).""",
            f"""Z úverov čerpaných v roku {account["year"]} použilo mesto {eur_m(account["loan_for_operations"], 1)} na bežné výdavky, a to na zimnú údržbu, vodné a stočné. Zákon to v tom roku výnimočne dovoľoval ({docs["audit_report"]}, s. 10, a {docs["audit_protocol"]}, s. 32).""",
        ],
        "result_text": f"""Bežný a kapitálový rozpočet spolu skončili v roku {result["year"]} <strong>{ended(result["result"])}</strong>, o rok skôr {ended(before["result"])}. Mesto v roku {account["year"]} okrem úverov použilo {eur_m(account["reserve_fund_used"], 1)} z rezervného fondu a {eur_m(account["previous_years_fund_used"], 1)} z fondu minulých rokov.""",
        "result_note": f"""Prijaté úvery, splátky a iné finančné operácie v grafe nie sú. Po odpočítaní peňazí, ktoré mesto musí podľa zákona presunúť do ďalšieho roka, skončilo v roku {account["year"]} so schodkom {eur_m(-account["adjusted_result"], 1)}. Zdroj: {docs["account_2025"]} (s. 2, 8 a 11), {docs["archive"]} a {docs["archive_old"]}.""",
        "accounts_text": f"""Rok {last["year"]} uzavrelo mesto s účtovn{"ou stratou" if last["net_result"] < 0 else "ým ziskom"} <strong>{eur_m(abs(last["net_result"]), 1)}</strong>. V strate bolo v rokoch {", ".join(losses[:-1])} a {losses[-1]}. V roku {first["year"]} malo výnosy {eur_m(first["rev_net"], 1)} a náklady {eur_m(first["exp_net"], 1)}, v roku {last["year"]} výnosy {eur_m(last["rev_net"], 1)} a náklady {eur_m(last["exp_net"], 1)}.""",
        "provisions_note": f"""Výnosy a náklady uvádzame bez rezerv a opravných položiek. V rokoch {early[0]["year"]} až {early[-1]["year"]} zvyšovali výnosy o {span("provisions_rev")} ročne a náklady o {span("provisions_exp")}.""",
        "net_note": f"""Tu uvádzame výsledok zo závierky vrátane rezerv a opravných položiek. Stratu za rok {last["year"]} pripisuje mesto novému kľúču, podľa ktorého odhaduje rezervy a opravné položky ({docs["account_2025"]}, s. 16 a 17). Tie zhoršili výsledok o {eur_m(last["provisions_exp"] - last["provisions_rev"], 1)}. Zvyšok straty záverečný účet osobitne nevysvetľuje. Do nákladov sa počítajú aj odpisy, teda opotrebenie majetku ({eur_m(last["asset_depreciation"], 1)} v roku {last["year"]}). Peniaze pri nich z účtu neodchádzajú.""",
        "sources_text": f"""Dane tvoria {pct(last["tax_revenues"], last["rev_net"], 0)} výnosov mesta. Transfery školám, organizáciám a ďalším príjemcom tvoria {pct(last["transfers_exp"], last["exp_net"], 0)} nákladov, mzdy a odvody zamestnancov mesta {pct(last["personnel"], last["exp_net"], 0)}. Na autobusovú a trolejbusovú mestskú dopravu išlo z rozpočtu {eur_m(account["bus_transport"] + account["trolleybus_transport"], 1)} ({docs["account_2025"]}, príloha č. 1, s. 30). NKÚ zaraďuje peniaze pre dopravcov medzi bežné transfery mesta ({docs["audit_protocol"]}, s. 14).""",
        "expenses": {**expenses(c), "transfers_exp": ("Transfery", "školy, mestské organizácie a ďalší príjemcovia")},
        "taxes_text": [
            f"""Podiel na dani z príjmov posiela mestu štát. Daň z nehnuteľností si mesto určuje a vyberá samo. V roku 2022 z nej malo {eur_m(history_by_year[2022]["property_tax"], 1)}, o rok neskôr {eur_m(history_by_year[2023]["property_tax"], 1)}.""",
            f"""V roku {last["year"]} dostalo mesto z dane z príjmov o {eur_m(tax_before["income_tax"] - tax_last["income_tax"], 1)} menej ako o rok skôr. V záverečnom účte (s. 3 a 4) to vysvetľuje zmenou zákona: materské školy platí od januára 2025 štátny rozpočet a podiel obcí na dani klesol zo 70 % na 55,1 %. Bežné transfery z verejnej správy, najmä pre školy, zároveň stúpli z {eur_m(account["public_transfers_previous"], 1)} na {eur_m(account["public_transfers"], 1)}.""",
        ],
        "taxes_note": f"""Ide o peniaze, ktoré mesto v danom roku naozaj prijalo. Rozpočet zahŕňa aj mestské školy a štátne peniaze pre ne ({docs["controller_2025"]}, s. 3). Od roku 2018 sú v bežných príjmoch aj platby za stravu v školách a príjmy z podnikateľskej činnosti mesta ({docs["account_2018"]}, s. 7), staršie roky sú preto o tieto príjmy nižšie. Kapitálové granty sú len domáce (rozpočtová položka 320), v roku 2020 mesto dostalo aj {eur(account["foreign_capital_grants_2020"])} zo zahraničia. Zdroj: {docs["account_2025"]} (s. 2, 3 a 8), {docs["archive"]} a {docs["archive_old"]}.""",
        "budget_text": f"""Rozpočet zahŕňa aj mestské školy a štátne peniaze pre ne. Na investície si mesto na rok {budget["year"]} schválilo {eur_m(cap["approved"], 1)}, polročná správa počíta s {eur_m(cap["amended"], 1)}. Do {day(until)} minulo {eur_m(cap["executed"], 1)}, teda {fmt_pct(cap["pct"], 1)}.""",
        "programs_text": f"""Najviac peňazí išlo na program {escape(top_program["name"])} ({eur_m(top_program["executed"], 1)}), do ktorého patria školy. Sumy zahŕňajú bežné aj kapitálové výdavky, investície sú pod nimi uvedené aj samostatne. Finančné operácie v týchto sumách nie sú.""",
        "items_text": f"""Z kapitálových výdavkov do {day(until)} pripadlo {pct(top_cap["capital"]["executed"], cap["executed"], 0)} na program {escape(top_cap["name"])}, do ktorého patria cesty a parkovanie. V tabuľke je osem z dvanástich programov, v ktorých mesto minulo na investície najviac. Vo zvyšných štyroch to bolo spolu {eur(other_programs)}.""",
        "budget_note": f"""Percentá ukazujú, akú časť upraveného rozpočtu mesto už prijalo alebo minulo. Upravený rozpočet sa v správe volá očakávaná skutočnosť. Zdroj: {docs["budget_2026"]}, tabuľková časť, s. 1 až 4.""",
        "watch_heading": "Mzdy, pokuty, záväzky a rezervný fond",
        "watch_note": f"""Pokuty: {docs["account_2025"]} (s. 6). Záväzky po splatnosti: {docs["audit_protocol"]} (s. 29) a {docs["account_2025"]} (s. 16). Dlhy voči mestu: {docs["report_2025"]} (príloha č. 3, tabuľka č. 4), záverečný účet uvádza {eur_m(account["overdue_receivables_account"], 1)} (príloha č. 4). Rezervný fond: {docs["account_2025"]} (s. 21). Inflácia: harmonizovaný index spotrebiteľských cien, Eurostat.""",
        "cards": [
            (
                f"""Osobné náklady mesta ({last["year"]})""",
                eur_m(last["personnel"], 1),
                f"""O rok skôr {eur_m(prev["personnel"], 1)}. Spolu so školami, organizáciou ZAaRES a firmami, ktoré mesto ovláda, {eur_m(kons_last["personnel"], 1)}.""",
            ),
            (
                f"""Príjmy z pokút a penále ({last["year"]})""",
                eur_k(c.fines[last["year"]]),
                f"""O rok skôr {eur_k(c.fines[prev["year"]])}. Nárast pripisuje mesto objektívnej zodpovednosti.""",
            ),
            (
                f"""Neuhradené faktúry od dodávateľov ({last["year"]})""",
                eur_m(last["suppliers_payable"], 1),
                f"""O rok skôr {eur_m(prev["suppliers_payable"], 1)}. Patria sem aj faktúry pred splatnosťou.""",
            ),
            (
                f"""Záväzky mesta po splatnosti ({account["year"]})""",
                eur_k(account["overdue_payables"]),
                "Zistil to NKÚ. Mesto v záverečnom účte uviedlo, že žiadne nemalo.",
            ),
            (
                f"""Dlhy voči mestu po splatnosti ({account["year"]})""",
                eur_m(account["overdue_receivables"], 1),
                f"""O rok skôr {eur_m(account["overdue_receivables_previous"], 1)}. Ide o sumu pred odpočítaním opravných položiek.""",
            ),
            (
                f"""Rezervný fond na konci roka {account["year"]}""",
                eur_m(account["reserve_fund_end"], 1),
                f"""Na začiatku roka v ňom bolo {eur_m(account["reserve_fund_start"], 1)}. Počas roka doň mesto vložilo {eur_m(account["reserve_fund_added"], 1)} a použilo {eur_m(account["reserve_fund_used"], 1)}.""",
            ),
        ],
        "companies_text": f"""V tabuľke sú firmy, v ktorých má mesto aspoň 20-percentný podiel (okrem firmy BB - Biopower), a príspevková organizácia ZAaRES. Stratu v roku {last["year"]} vykázali {loss_text}. Bankám najviac dlhujú {borrower_text}. Sumy platia za celú firmu, aj keď mesto vlastní len jej časť."""
        if in_loss
        else f"""V tabuľke sú firmy, v ktorých má mesto aspoň 20-percentný podiel (okrem firmy BB - Biopower), a príspevková organizácia ZAaRES. Bankám najviac dlhujú {borrower_text}. Sumy platia za celú firmu, aj keď mesto vlastní len jej časť.""",
        "group_text": f"""Mesto zostavuje aj konsolidovanú závierku, v ktorej je spolu so svojimi školami, organizáciou ZAaRES a firmami, ktoré ovláda. Na konci roka {last["year"]} mali spolu bankové úvery <strong>{eur_m(kons_last["bank_loans"], 1)}</strong>, z toho samotné mesto {eur_m(last["bank_loans"], 1)} a firma MBB {eur_m(mbb["bank_loans"], 1)}. Ich majetok mal hodnotu <strong>{eur_m(kons_last["assets"], 1)}</strong>. Úvery dopravného podniku, firmy STEFE a Domu kultúry v tom nie sú, mesto v nich nemá väčšinu ({docs["report_2025"]}, s. 103).""",
        "group_note": f"""Úvery firiem sa do zákonného limitu dlhu nerátajú. V tabuľke nie sú mestské školy, ktorých výdavky sú priamo v rozpočte mesta, Investorský útvar mesta, ktorý v roku 2025 nevyvíjal činnosť, ani firma BB - Biopower (40 %), ktorá nemá v RÚZ závierku za rok 2025. Menší podiel má mesto v Stredoslovenskej vodárenskej spoločnosti (10,77 %) a v BIC Banská Bystrica (14,42 %). Zdroj podielov: {docs["report_2025"]}, s. 103. Po kliknutí na názov sa otvoria závierky v RÚZ.""",
        "method": [
            f"""<strong>Účtovná závierka a rozpočet.</strong> Výnosy, náklady, úvery a majetok sú zo závierok v <a href="{REGISTER}">Registri účtovných závierok MF SR</a>. Účtovníci ich priraďujú k roku, s ktorým súvisia, aj keď sa platilo inokedy. Príjmy, výdavky, dane a investície sú zo záverečných účtov. V nich sú peniaze, ktoré mesto a jeho rozpočtové organizácie naozaj prijali a zaplatili, vrátane štátnych peňazí pre školy. Čísla z týchto dvoch zdrojov preto priamo neporovnávajte.""",
            "<strong>Dokumenty.</strong> Väčšina odkazov na dokumenty mesta otvorí súbor ZIP. Mesto v ňom zverejnilo aj prílohy alebo ďalšie materiály zastupiteľstva. Strany záverečných účtov sú z úvodnej správy.",
            f"""<strong>Dlh.</strong> Uvádzame dlh podľa zákona, ako ho každý rok vyčíslilo mesto. Sumu za každý rok sme porovnali so súvahou. V roku 2014 k dlhu patrili aj investičné dodávateľské úvery ({eur_m(typed[2014]["other_loans"], 1)}), ktoré v súvahe neboli medzi bankovými úvermi. V rokoch 2020 až 2022 k nemu okrem bankových úverov patrila aj návratná výpomoc od štátu ({eur_m(c.by_year[2022]["state_loans"], 1)}), ktorú vláda v roku 2023 odpustila ({docs["account_2023"]}, s. 23). V rokoch 2015, 2017 až 2020, 2022, 2023 a 2025 mesto od úverov odpočítalo tie, ktorými dočasne platí projekty z fondov EÚ, najviac {eur_k(-min(r["other_loans"] for r in typed.values()))} v roku 2015. Súvaha zahŕňa aj úroky, ktoré ešte neboli zaplatené, v roku 2025 to bolo {eur(last["bank_loans"] - typed[last["year"]]["principal"])}.""",
            "<strong>Pokuty.</strong> Ide o peniaze, ktoré mesto prijalo z pokút, penále a iných sankcií (rozpočtová položka 222).",
            f"""<strong>Dlh na obyvateľa.</strong> Dlh k 31. decembru delíme počtom obyvateľov s trvalým pobytom k rovnakému dňu. Zdroj: {docs["residents"]}. Na konci roka 2020 uvádzal úrad {residents(2020)} obyvateľov, o rok neskôr {residents(2021)}. Rad medzitým ovplyvnilo sčítanie v roku 2021, takže údaje spred sčítania a po ňom sa nedajú presne porovnať.""",
        ],
        "sources": f"""<a href="{REGISTER}">Register účtovných závierok MF SR (Banská Bystrica, IČO 00313271, a mestské organizácie)</a>, {docs["archive"]}, {docs["archive_old"]} a {docs["audit_report"]}""",
    }
