"""Settings and own sentences of the page about Nitra."""

from html import escape

from common.charts import day, eur, eur_k, eur_m, fmt_pct, pct
from common.city import City
from common.texts import REVENUES, RUZ_ENTITY_URL

CITY = City(
    slug="nitra",
    name="Nitra",
    genitive="Nitry",
    ico="00308307",
    ruz_id=27830,
    fines_name="Vybrané pokuty a penále",
    fines_in_thousands=True,
)
REGISTER = RUZ_ENTITY_URL.format(CITY.ruz_id)
PLACES = ("", "druhý ", "tretí ", "štvrtý ", "piaty ", "šiesty ", "siedmy ")


def texts(c) -> dict:
    first, last, prev, account, budget, docs, until = c.first, c.last, c.prev, c.account, c.budget, c.docs, c.until
    legal, history_by_year, indiv = c.legal, c.history_by_year, c.indiv
    typed_budget, earlier = c.official["budget"], c.official["earlier_years"]
    kons_last = c.kons_by_year[last["year"]]
    min_int = min(indiv, key=lambda r: r["interest_exp"])
    peak_cash = max(indiv, key=lambda r: r["cash"])
    peak_ratio = max(c.limits, key=lambda r: r["debt_pct"])
    ratio = {r["year"]: r["debt_pct"] for r in c.limits}
    # In 2014 and 2015 the city did not count the invoices that the banks bought from the builders
    debt_with_invoices = first["debt"] + earlier["supplier_loans_2014"]
    wave = indiv[1:]
    invested = sum(history_by_year[r["year"]]["capital_expenses"] for r in wave)
    grants = sum(history_by_year[r["year"]]["capital_grants"] for r in wave)
    foreign_grants = earlier["foreign_capital_grants_2015"] + earlier["foreign_capital_grants_2016"]
    school_grants = earlier["school_capital_grants_2022"] + earlier["school_capital_grants_2024"]
    top_invest = max(wave, key=lambda r: history_by_year[r["year"]]["capital_expenses"])["year"]
    result, before = c.results[-1], c.results[-2]
    ended = lambda r: f"{'so schodkom' if r['result'] < 0 else 's prebytkom'} {eur_m(abs(r['result']), 1)}"
    current_deficits = [str(r["year"]) for r in c.results if r["current"] < 0]
    current_sentence = (
        f"V schodku bol bežný rozpočet v rokoch {', '.join(current_deficits)}." if current_deficits
        else f"V prebytku bol každý rok od roku {c.results[0]['year']}."
    )
    tax_first, tax_last = history_by_year[first["year"]], history_by_year[last["year"]]
    cap = budget["expenses"]["capital"]
    losses = [str(r["year"]) for r in indiv if r["net_result"] < 0]
    top_program = budget["programs"][0]
    top_cap = max(budget["programs"], key=lambda p: p["capital"]["executed"])
    in_loss = [f"{escape(e['name'])} ({eur_k(-e['net_result'])})" for e in c.entities if e["net_result"] < 0]
    loss_sentence = f"V strate skončili: {', '.join(in_loss)}." if in_loss else "Žiadna z nich neskončila v strate."
    borrowers = " a ".join(f"{escape(e['name'])} ({eur_m(e['bank_loans'], 1)})" for e in c.entities if e["bank_loans"] > 0)
    residents = lambda year: f"{history_by_year[year]['residents']:,}".replace(",", "\u00a0")
    lowest = c.peer_rank == len(c.peers)
    peer_place = "najnižší podiel z ôsmich krajských miest" if lowest else f"{PLACES[c.peer_rank - 1]}najvyšší podiel z ôsmich krajských miest"
    texts = {
        "lead": f"""Na konci roka {last["year"]} dlhovala Nitra <strong>{eur_m(last["debt"], 1)}</strong>, teda {eur(last["debt_per_capita"])} na každého obyvateľa s trvalým pobytom. Na konci roka {first["year"]} to bolo {eur_m(first["debt"], 1)} a ďalších {eur_m(earlier["supplier_loans_2014"], 1)} dlhovalo mesto bankám za obnovu ciest, tieto záväzky však vtedy do dlhu nepočítalo. Ceny na Slovensku za ten čas vzrástli o {fmt_pct(c.price_growth * 100, 0)}. Podľa zákona smie dlh dosiahnuť najviac 60 % bežných príjmov predchádzajúceho roka, Nitra bola v roku {legal["year"]} na <strong>{fmt_pct(legal["debt_pct"], 2)}</strong>.""",
        "intro_note": f"""Údaje sú z účtovných závierok mesta a mestských organizácií za roky {first["year"]} až {last["year"]}, ktoré zverejňuje ministerstvo financií v Registri účtovných závierok (RÚZ), a zo záverečných účtov, výročných správ a rozpočtov mesta. Osobné údaje na stránke nie sú.""",
        "debt_text": [
            f"""Celý dlh na konci roka {last["year"]} tvoria bankové úvery. Do roka z nich musí mesto splatiť {eur_m(last["short_term_loans"], 1)}, zvyšných {eur_m(last["long_term_loans"], 1)} neskôr. Úroky ho v roku {last["year"]} stáli <strong>{eur_k(last["interest_exp"])}</strong>, najmenej to bolo v roku {min_int["year"]} ({eur_k(min_int["interest_exp"])}). V roku {account["year"]} si požičalo {eur_m(account["loans_received"], 1)} a na istinách splatilo {eur_m(account["principal_paid"], 1)}, z toho {eur_m(account["principal_paid_banks"], 1)} bankám a zvyšok Štátnemu fondu rozvoja bývania.""",
            f"""Od začiatku roka {budget["year"]} do {day(until)} si mesto požičalo ďalších {eur_m(budget["loans_received"], 1)} a bankám splatilo {eur_m(typed_budget["principal_paid_banks"], 1)}. K {day(until)} dlh dosiahol <strong>{eur_m(typed_budget["debt"], 1)}</strong>, teda {fmt_pct(typed_budget["debt_pct"], 2)} bežných príjmov roka {last["year"]}. V roku {budget["year"]} si mesto dohodlo ďalší úver na {eur_m(typed_budget["new_loan"], 1)}, do {day(until)} však z neho nečerpalo nič ({docs["budget_2026"]}, s. 67).""",
        ],
        "debt_note": [
            f"""Na konci rokov 2016 až 2023 boli v dlhu aj faktúry za obnovu ciest a za investičné akcie, ktoré banky odkúpili od zhotoviteľov. Na konci roka 2015 to bolo {eur_m(earlier["supplier_loans_2015"], 1)}, no mesto ich vtedy do dlhu nezapočítalo. V stanovisku hlavného kontrolóra sa uvádza, že s nimi by dlh dosiahol {fmt_pct(earlier["controller_ratio_2015"], 0)} bežných príjmov roka 2015 ({docs["controller_2015"]}, s. 4). Z dlhu na konci roka 2016 na ne pripadlo {eur_m(earlier["supplier_loans_2016"], 1)} ({docs["account_2016"]}, s. 136 v PDF), bez nich by dlh oproti roku 2015 klesol. Na konci roka 2023 z nich zostávalo {eur_m(earlier["supplier_loans_2023"], 1)} ({docs["account_2023"]}, s. 67) a v roku 2024 ich mesto splatilo ({docs["account_2024"]}, s. 86).""",
            f"""Najviac peňazí na účtoch malo mesto na konci roka {peak_cash["year"]} ({eur_m(peak_cash["cash"], 1)}). Úvery zo Štátneho fondu rozvoja bývania ({eur_m(account["housing_fund_loans"], 1)} na konci roka {account["year"]}) sa podľa zákona do dlhu nezapočítavajú ({docs["account_2025"]}, s. 69 a 70).""",
        ],
        "limits_text": f"""Dlh sa podľa zákona porovnáva s bežnými príjmami za predchádzajúci rok. Od 50 % musí mesto prijať opatrenia na jeho zníženie, nad 60 % si už nesmie požičať. V roku {legal["year"]} bol dlh na <strong>{fmt_pct(legal["debt_pct"], 2)}</strong>, od roku {c.limits[0]["year"]} bol najvyššie v roku {peak_ratio["year"]} ({fmt_pct(peak_ratio["debt_pct"], 2)}). Ročné splátky istín a úrokov smú tvoriť najviac 25 % bežných príjmov predchádzajúceho roka, od ktorých sa odpočítajú dotácie a iné účelové peniaze. V Nitre to v roku {account["year"]} bolo {fmt_pct(account["service_pct"], 2)}.""",
        "limits_note": f"""Podiel za roky 2020 až 2025 vypočítalo mesto podľa § 17 zákona č. 583/2004 Z. z. Zdroj: {docs["account_2025"]} (s. 70 a 71), {docs["account_2024"]} (s. 87), {docs["account_2023"]} (s. 68), {docs["account_2022"]} (s. 172) a {docs["account_2021"]} (s. 166). Pre roky 2014 až 2019 sme pomer dlhu k príjmom predchádzajúceho roka v dokumentoch mesta nenašli, preto sme ho vypočítali z dlhu a bežných príjmov. Stanoviská kontrolóra za roky 2015 až 2018 a 2020 až 2022 delia dlh príjmami toho istého roka, takže uvádzajú iné percentá. Za rok 2018 je to {fmt_pct(earlier["controller_ratio_2018"], 2)} ({docs["controller_2018"]}, s. 5), podľa príjmov predchádzajúceho roka vychádza {fmt_pct(ratio[2018], 2)}. Do bežných príjmov patria aj štátne peniaze na školy, takže keď ich štát zvýši, podiel dlhu klesne.""",
        "peers_text": f"""Nitra dlhovala bankám {fmt_pct(c.own_peer["debt_pct"], 1)} svojich ročných výnosov, čo je {peer_place}.""",
        "invest_text": [
            f"""V rokoch {wave[0]["year"]} až {last["year"]} minulo mesto na investície (v rozpočte sú to kapitálové výdavky) <strong>{eur_m(invested, 1)}</strong>. Z tuzemských grantov na investície dostalo {eur_m(grants, 1)}. V tejto sume nie sú zahraničné granty na investície z rokov 2015 a 2016, spolu {eur_m(foreign_grants, 1)} ({docs["account_2015"]}, s. 35 v PDF, a {docs["account_2016"]}, s. 36 v PDF), ani granty, ktoré dostali priamo mestské školy ({eur_k(school_grants)}). Ak k dlhu na konci roka {first["year"]} pripočítame faktúry odkúpené bankami, bolo to {eur_m(debt_with_invoices, 1)}. Do konca roka {last["year"]} dlh oproti tejto sume {"klesol" if last["debt"] < debt_with_invoices else "narástol"} o <strong>{eur_m(abs(last["debt"] - debt_with_invoices), 1)}</strong>.""",
            f"""Najviac mesto investovalo v roku {top_invest} ({eur_m(history_by_year[top_invest]["capital_expenses"], 1)}). Na Kreatívne centrum vtedy minulo {eur_m(earlier["creative_centre_2023"], 1)}, táto suma zahŕňa aj bežné výdavky ({docs["account_2023"]}, s. 19). Na projekty z fondov EÚ si v decembri 2023 požičalo {eur_m(earlier["bridge_loan_2023"], 1)} a v roku 2024 ich vrátilo. Tento úver sa podľa zákona do dlhu nezapočítava, preto nie je v grafe dlhu a peňazí na účtoch ani v zmene dlhu v grafe pod týmto textom.""",
            f"""Bežný rozpočet, z ktorého mesto platí prevádzku, skončil v roku {result["year"]} s prebytkom {eur_m(result["current"], 1)}. {current_sentence}""",
        ],
        "result_text": f"""Bežný a kapitálový rozpočet spolu skončili v roku {result["year"]} <strong>{ended(result)}</strong>, o rok skôr {ended(before)}.""",
        "result_note": f"""Prijaté úvery, splátky, peniaze z fondov a iné finančné operácie v grafe nie sú. Zdroj: {docs["account_2025"]} (s. 5), pre staršie roky {docs["archive"]} a {docs["archive_reports"]}.""",
        "accounts_text": f"""Rok {last["year"]} uzavrelo mesto s {"účtovnou stratou" if last["net_result"] < 0 else "účtovným ziskom"} <strong>{eur_m(abs(last["net_result"]), 1)}</strong>. V strate bolo v rokoch {", ".join(losses[:-1])} a {losses[-1]}. Ročné výnosy od roku {first["year"]} narástli zo {eur_m(first["rev_net"], 1)} na {eur_m(last["rev_net"], 1)}, náklady z {eur_m(first["exp_net"], 1)} na {eur_m(last["exp_net"], 1)}.""",
        "sources_text": f"""Dane tvoria {pct(last["tax_revenues"], last["rev_net"], 0)} výnosov mesta. Transfery organizáciám, školám a dopravcovi MHD tvoria {pct(last["transfers_exp"], last["exp_net"], 0)} nákladov, mzdy a odvody zamestnancov mesta {pct(last["personnel"], last["exp_net"], 0)}.""",
        "revenues": {**REVENUES, "other_rev": ("Ostatné výnosy", "nájomné, parkovanie, služby, pokuty, predaj majetku, zrušené rezervy")},
        "taxes_text": [
            f"""Podiel na dani z príjmov posiela mestu štát. Daň z nehnuteľností si mesto určuje a vyberá samo. V roku {first["year"]} z nej malo {eur_m(tax_first["property_tax"], 1)}, v roku {last["year"]} to bolo {eur_m(tax_last["property_tax"], 1)}.""",
            f"""V roku {account["year"]} dostalo mesto z dane z príjmov o {eur_m(-account["income_tax_change"], 1)} menej ako o rok skôr. Hlavná kontrolórka to vysvetľuje zmenou prerozdeľovania tejto dane, pri ktorej sa podiel obcí znížil zo {fmt_pct(account["income_tax_share_before"], 0)} na {fmt_pct(account["income_tax_share"], 1)}. Bežné granty a transfery zároveň stúpli o {eur_m(account["grants_change"], 1)}, pretože materské školy od roku 2025 financuje štát ({docs["controller_2025"]}, s. 4).""",
        ],
        "taxes_note": f"""Ide o peniaze, ktoré mesto v danom roku naozaj prijalo a zaplatilo. Bežné príjmy a výdavky a kapitálové výdavky zahŕňajú aj mestské školy. Kapitálové granty sú len tuzemské granty samotného mesta (položka 320), bez zahraničných grantov a bez grantov škôl. Zdroj: {docs["account_2025"]} (s. 5 a 9), {docs["account_2024"]} (s. 5 a 9), {docs["account_2023"]} (s. 6, 10 a 11) a {docs["archive_reports"]} za roky 2014 až 2022.""",
        "budget_text": [
            f"""Na investície si mesto na rok {budget["year"]} schválilo {eur_m(cap["approved"], 1)} a počas prvého polroka túto sumu {"znížilo" if cap["amended"] < cap["approved"] else "zvýšilo"} na {eur_m(cap["amended"], 1)}. Do {day(until)} minulo {eur_m(cap["executed"], 1)}, teda {fmt_pct(cap["pct"], 1)}. Upravený rozpočet počítal s úvermi {eur_m(typed_budget["loans_planned"], 1)}, mesto z nich do {day(until)} čerpalo {eur_m(budget["loans_received"], 1)}.""",
            "Rozpočet zahŕňa mesto aj jeho rozpočtové organizácie, teda základné školy, spojené materské školy, základnú umeleckú školu a centrum voľného času.",
        ],
        "programs_text": f"""Najviac peňazí išlo na program {escape(top_program["name"])} ({eur_m(top_program["executed"], 1)}), do ktorého patria aj štátne peniaze pre školy. Sumy zahŕňajú bežné aj kapitálové výdavky, investície sú pod nimi uvedené aj samostatne. Splátky úverov a vrátené zábezpeky, ktoré mesto vedie najmä v programoch Bývanie a Správa majetku mesta, sme vynechali.""",
        "items_text": f"""Z kapitálových výdavkov do {day(until)} pripadlo {pct(top_cap["capital"]["executed"], cap["executed"], 0)} na program {escape(top_cap["name"])}. V tabuľke je osem programov, ktoré na investície minuli najviac.""",
        "budget_note": f"""Percentá ukazujú, akú časť upraveného rozpočtu mesto už prijalo alebo minulo. Vo finančných operáciách sú aj zábezpeky, ktoré mesto nerozpočtuje: prijalo {eur_k(typed_budget["deposits_received"])} a vrátilo {eur_k(typed_budget["deposits_returned"])}. Po {day(until)} mesto rozpočet ešte menilo ({docs["archive"]}), tieto zmeny v tabuľkách nie sú. Zdroj: {docs["budget_2026"]} (s. 4, 9 a 87 až 185) a {docs["approved_2026"]} (s. 8).""",
        "watch_heading": "Mzdy, pokuty, záväzky a rezervný fond",
        "watch_text": f"""Osobné náklady samotného mesta, teda mzdy a odvody jeho zamestnancov, stúpli z {eur_m(first["personnel"], 1)} v roku {first["year"]} na {eur_m(last["personnel"], 1)} v roku {last["year"]}. Tieto roky sa nedajú presne porovnať. V marci 2016 mesto zrušilo príspevkovú organizáciu Mestské služby ({docs["report_2016"]}, s. 12) a odvtedy má namiesto nej vlastné Stredisko mestských služieb. Od júla 2025 je osem spojených materských škôl samostatnými organizáciami ({docs["account_2025"]}, s. 12), takže v nákladoch samotného mesta za rok 2025 sú mzdy ich zamestnancov len za prvý polrok.""",
        "watch_note": f"""Pokuty: rozpočtová položka 222. Po splatnosti: {docs["account_2025"]} (s. 67). Rezervný fond: {docs["account_2025"]} (s. 57) a {docs["budget_2026"]} (s. 59). Inflácia: harmonizovaný index spotrebiteľských cien, Eurostat.""",
        "cards": [
            (
                f"""Osobné náklady mesta ({last["year"]})""",
                eur_m(last["personnel"], 1),
                f"""O rok skôr {eur_m(prev["personnel"], 1)}. S mestskými školami, organizáciami a firmami spolu {eur_m(kons_last["personnel"], 1)}.""",
            ),
            (
                f"""Vybrané pokuty a penále ({last["year"]})""",
                eur_k(c.fines[last["year"]]),
                f"""O rok skôr {eur_k(c.fines[prev["year"]])}.""",
            ),
            (
                f"""Neuhradené faktúry od dodávateľov ({last["year"]})""",
                eur_m(last["suppliers_payable"], 1),
                f"""O rok skôr {eur_m(prev["suppliers_payable"], 1)}. Žiadny záväzok mesta nebol podľa záverečného účtu po splatnosti.""",
            ),
            (
                f"""Dlhy voči mestu po splatnosti ({account["year"]})""",
                eur_m(account["overdue_receivables"], 1),
                f"""O rok skôr {eur_m(account["overdue_receivables_previous"], 1)}. Najviac chýba na dani z nehnuteľností ({eur_m(account["overdue_property_tax"], 1)}) a na poplatku za odpad ({eur_m(account["overdue_waste_fee"], 1)}). Ide o sumy pred odpočítaním opravných položiek.""",
            ),
            (
                f"""Rezervný fond na konci roka {account["year"]}""",
                eur_m(account["reserve_fund_end"], 1),
                f"""Na začiatku roka v ňom bolo {eur_m(account["reserve_fund_start"], 1)}. K {day(until)} v ňom zostávalo {eur_m(typed_budget["reserve_fund"], 1)}.""",
            ),
            (
                f"""Výnosy budúcich období ({last["year"]})""",
                eur_m(last["deferred_grants"], 1),
                "Sú to najmä investičné dotácie, ktoré mesto účtuje do výnosov postupne, počas životnosti stavieb (účet 384).",
            ),
        ],
        "companies_text": f"""V tabuľke sú všetky štyri firmy, ktoré mesto ovláda, a Správa zariadení sociálnych služieb, jediná príspevková organizácia mesta, ktorá v roku {last["year"]} hospodárila. {loss_sentence} Bankové úvery majú {borrowers}. Sumy platia za celú firmu, aj keď mesto vlastní len jej časť.""",
        "group_text": f"""Mesto zostavuje aj konsolidovanú závierku, v ktorej je spolu so svojimi školami, organizáciami a firmami, ktoré ovláda. Na konci roka {last["year"]} mali spolu bankové úvery <strong>{eur_m(kons_last["bank_loans"], 1)}</strong>, z toho samotné mesto {eur_m(last["bank_loans"], 1)}. Zvyšok sú úvery teplárenskej spoločnosti a Nitrianskej investičnej. Majetok mesta, škôl, organizácií a firiem mal spolu hodnotu <strong>{eur_m(kons_last["assets"], 1)}</strong>.""",
        "group_note": f"""Úvery firiem sa do zákonného limitu dlhu nerátajú. Bankové úvery za rok 2023, mesta ({eur_m(c.by_year[2023]["bank_loans"], 1)}) aj konsolidované, zahŕňajú preklenovací úver na projekty EÚ ({eur_m(earlier["bridge_loan_2023"], 1)}), ktorý do zákonného dlhu nepatrí. V tabuľke firiem nie sú mestské školy, ktorých výdavky sú priamo v rozpočte mesta, ani príspevková organizácia Kreatívne centrum Nitra. Tá v roku {last["year"]} nevykonávala žiadnu hospodársku činnosť, nemala majetok ani bankový účet a jej úlohy plnil mestský úrad ({docs["controller_2025"]}, s. 9). Mesto má aj 9,54 % akcií Západoslovenskej vodárenskej spoločnosti. Zdroj podielov: {docs["notes_2025"]} (s. 10 poznámok). Po kliknutí na názov sa otvoria závierky v RÚZ.""",
        "method": [
            f"""<strong>Účtovná závierka a rozpočet.</strong> Výnosy, náklady, úvery a majetok sú zo závierok v <a href="{REGISTER}">Registri účtovných závierok MF SR</a>. Účtovníci ich priraďujú k roku, s ktorým súvisia, aj keď sa platilo inokedy. Príjmy, výdavky, dane a investície sú z rozpočtov. V nich sú peniaze, ktoré mesto a jeho rozpočtové organizácie naozaj prijali a zaplatili, vrátane štátnych peňazí pre školy. Čísla z týchto dvoch zdrojov sa preto nedajú priamo porovnávať.""",
            f"""<strong>Dlh.</strong> Uvádzame dlh podľa zákona, ako ho každý rok vyčíslilo mesto. Sumu za každý rok sme porovnali so súvahou. Zhoduje sa s bankovými úvermi a pôžičkami od štátu vo všetkých rokoch okrem roka 2023, v ktorom zákonný dlh neobsahuje preklenovací úver na projekty EÚ ({eur_m(earlier["bridge_loan_2023"], 1)}). V rokoch 2020 až 2022 patrila k dlhu aj návratná výpomoc od štátu ({eur_m(earlier["state_aid_2020_2022"], 1)}).""",
            "<strong>Pokuty.</strong> Ide o príjem mesta. Počítame len zaplatené pokuty, penále a iné sankcie (rozpočtová položka 222).",
            f"""<strong>Dlh na obyvateľa.</strong> Dlh k 31. decembru delíme počtom obyvateľov s trvalým pobytom k rovnakému dňu ({docs["residents"]}). Sčítanie v roku 2021 tento rad prerušilo. Na konci roka 2020 mala Nitra {residents(2020)} obyvateľov, o rok neskôr {residents(2021)}, takže údaje spred sčítania a po ňom sa nedajú presne porovnať.""",
        ],
        "sources": f"""<a href="{REGISTER}">Register účtovných závierok MF SR (Nitra, IČO 00308307, a mestské organizácie)</a>, {docs["archive"]} a {docs["archive_reports"]}""",
    }
    if lowest:
        texts["headline"] = "Nitra má v pomere k výnosom najnižší dlh z krajských miest"
    return texts
