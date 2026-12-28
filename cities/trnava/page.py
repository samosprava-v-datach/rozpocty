"""Settings and own sentences of the page about Trnava."""

from html import escape

from common.charts import day, eur, eur_k, eur_m, fmt_pct, pct
from common.city import City
from common.texts import RUZ_ENTITY_URL, expenses

CITY = City(
    slug="trnava",
    name="Trnava",
    genitive="Trnavy",
    ico="00313114",
    ruz_id=5170,
    debt_word="Bankové úvery",
    group_columns=("assets", "revenues", "cash"),
    fines_name="Vybrané pokuty a penále",
    fines_in_thousands=True,
    items_name="Podprogram alebo program",
    peers_left_out=("bratislava", "kosice"),  # their boroughs keep separate accounts
)
BUDGET_URL = "https://egov.trnava.sk/default.aspx?NavigationState=801:0:"
REGISTER = RUZ_ENTITY_URL.format(CITY.ruz_id)


def texts(c) -> dict:
    first, last, prev, account, budget, docs, updated = c.first, c.last, c.prev, c.account, c.budget, c.docs, c.updated
    legal, history, history_by_year, indiv, results = c.legal, c.history, c.history_by_year, c.indiv, c.results
    by_year, kons_by_year = c.by_year, c.kons_by_year
    personnel_growth, price_growth = c.personnel_growth, c.price_growth
    statutory_by_year = {r["year"]: r for r in c.limits}
    min_loans = min(indiv, key=lambda r: r["bank_loans"])
    peak_cash = max(indiv, key=lambda r: r["cash"])
    min_int = min(indiv, key=lambda r: r["interest_exp"])
    own_peer, peer_rank = c.own_peer, c.peer_rank
    wave = [r for r in indiv if r["year"] > min_loans["year"]]
    wave_debt = last["bank_loans"] - min_loans["bank_loans"]
    wave_inv = sum(history_by_year[r["year"]]["capital_expenses"] for r in wave)
    wave_grants = sum(history_by_year[r["year"]]["capital_grants"] for r in wave)
    # The portal lists only the city itself, without schools and other budgetary organisations
    approved = c.official["approved_budget"]
    outside_portal = ""
    if approved["year"] == budget["year"]:
        missing = approved["total"] - budget["expenses"]["total"]["approved"]
        outside_portal = (
            f" Celý schválený rozpočet na rok {approved['year']} počítal s príjmami aj výdavkami po {eur_m(approved['total'], 1)} "
            f"({docs['budget_2026']}). Na portáli z neho chýba {eur_m(missing, 1)} výdavkov."
        )
    cap = budget["expenses"]["capital"]
    cap_change = "znížilo" if cap["amended"] < cap["approved"] else "zvýšilo"
    cut_program = min(budget["programs"], key=lambda p: p["amended"] - p["approved"])
    now = history[-1]
    in_loss = [f"{escape(e['name'])} ({eur_k(-e['net_result'])})" for e in c.entities if e["net_result"] < 0]
    if not in_loss:
        loss_sentence = "Žiadna z nich neskončila v strate."
    elif len(in_loss) == 1:
        loss_sentence = f"V strate skončila jediná z nich, {in_loss[0]}."
    else:
        loss_sentence = f"V strate skončili {' a '.join(in_loss)}."
    borrowers = " a ".join(f"{escape(e['name'])} ({eur_m(e['bank_loans'], 1)})" for e in c.entities if e["bank_loans"] > 0)
    lowest_payables_since = next(
        (r["year"] for r in reversed(indiv[:-1]) if r["suppliers_payable"] < last["suppliers_payable"]), None
    )
    deficit_years = [r["year"] for r in indiv if r["net_result"] < 0]
    if deficit_years == [last["year"]]:
        deficit_sentence = (
            f"Po {len(indiv) - 1} rokoch v pluse skončilo mesto v roku {last['year']} s účtovnou stratou "
            f"<strong>{eur_m(-last['net_result'], 2)}</strong>."
        )
    else:
        deficit_sentence = (
            f"V roku {last['year']} dosiahlo mesto výsledok hospodárenia "
            f"<strong>{eur_m(last['net_result'], 2, signed=True)}</strong>."
        )
    return {
        "headline": f"Bankové úvery Trnavy od roku {min_loans['year']} narástli {'viac ako trojnásobne' if last['bank_loans'] >= 3 * min_loans['bank_loans'] else 'výrazne'}",
        "figures": [
            (f"""bankové úvery mesta na konci roka {last["year"]} ({eur(last["debt_per_capita"])} na obyvateľa)""", f"""{eur_m(last["bank_loans"], 1)}"""),
            (f"""peniaze na bankových účtoch mesta na konci roka {last["year"]}""", f"""{eur_m(last["cash"], 1)}"""),
            (f"""výsledok hospodárenia mesta za rok {last["year"]} (o rok skôr {eur_m(prev["net_result"], 1, signed=True)})""", f"""{eur_m(last["net_result"], 1, signed=True)}"""),
        ],
        "lead": f"""Na konci roka {last["year"]} dlhovala Trnava bankám <strong>{eur_m(last["bank_loans"], 1)}</strong>, teda {eur(last["debt_per_capita"])} na každého obyvateľa s trvalým pobytom. Na konci roka {min_loans["year"]} to bolo {eur_m(min_loans["bank_loans"], 1)}. Na účtoch malo mesto <strong>{eur_m(last["cash"], 1)}</strong>, o rok skôr {eur_m(prev["cash"], 1)}. V roku {legal["year"]} dosiahol dlh vypočítaný podľa zákona <strong>{fmt_pct(legal["debt_pct"], 2)}</strong> bežných príjmov predchádzajúceho roka. Zákon dovoľuje najviac 60 %.""",
        "intro_note": f"""Údaje sú z účtovných závierok mesta a mestských organizácií za roky {first["year"]} až {last["year"]}, ktoré zverejňuje ministerstvo financií v Registri účtovných závierok (RÚZ), z rozpočtov na portáli eGov mesta za roky {history[0]["year"]} až {budget["year"]} a zo záverečného účtu mesta. Neobsahujú osobné údaje.""",
        "debt_text": f"""Bankové úvery mesta klesli z {eur_m(first["bank_loans"], 1)} v roku {first["year"]} na {eur_m(min_loans["bank_loans"], 1)} v roku {min_loans["year"]}. Potom začali rásť a na konci roka {last["year"]} dosiahli <strong>{eur_m(last["bank_loans"], 1)}</strong>. Z toho {eur_m(last["long_term_loans"], 1)} sú dlhodobé úvery a {eur_m(last["short_term_loans"], 1)} krátkodobé. Úroky stáli mesto <strong>{eur_k(last["interest_exp"])}</strong> za rok {last["year"]}, najmenej to bolo v roku {min_int["year"]} ({eur_k(min_int["interest_exp"])}). V roku {now["year"]} si podľa portálu eGov do {day(updated)} požičalo ďalších {eur_m(now["loans_received"], 1)} a na istinách splatilo {eur_m(now["principal_paid"], 1)}.""",
        "debt_note": f"""Najviac peňazí na účtoch malo mesto na konci roka {peak_cash["year"]} ({eur_m(peak_cash["cash"], 1)}). Pokles v roku 2025 mesto vysvetľuje tým, že použilo peniaze z rezervného fondu a z poplatku za rozvoj (spolu takmer 5,5 mil. €) a minulo aj úver vyše 3 mil. €, ktorý mu na konci roka 2024 ešte ležal na účte ({docs["account_2025"]}, s. 41).""",
        "limits_text": f"""Podľa zákona sa dlh porovnáva s bežnými príjmami mesta a jeho škôl za predchádzajúci rok. Kým v roku {min_loans["year"]} tvoril {fmt_pct(statutory_by_year[min_loans["year"]]["debt_pct"], 2)} týchto príjmov, v roku {legal["year"]} to bolo <strong>{fmt_pct(legal["debt_pct"], 2)}</strong>. Keď dlh dosiahne 50 %, mesto musí prijať opatrenia na jeho zníženie. Nad 60 % si už nesmie požičať. Samostatný limit platí pre ročné splátky istín a úrokov: smú tvoriť najviac 25 % upravených príjmov, v Trnave to bolo {fmt_pct(legal["service_pct"], 2)}.""",
        "limits_note": f"""Podiel vypočítalo mesto podľa § 17 zákona č. 583/2004 Z. z. Zdroj: {docs["controller_2025"]} (s. 14 až 16), pre rok 2014 {docs["controller_2024"]}. Úvery zo Štátneho fondu rozvoja bývania ({eur_m(account["housing_fund_loans"], 1)}) sa do dlhu nepočítajú.""",
        "peers_text": f"""Bankové úvery a pôžičky od štátu sa v Trnave rovnali {fmt_pct(own_peer["debt_pct"], 1)} ročných výnosov mesta. Zo šiestich porovnávaných krajských miest je to {peer_rank}. najvyšší podiel.""",
        "peers_note": "Percentá sme vypočítali z účtovných závierok miest v RÚZ, bez rezerv a opravných položiek vo výnosoch. Dlh tu porovnávame s výnosmi mesta, nejde teda o zákonný ukazovateľ. Bratislava a Košice chýbajú, pretože ich mestské časti vedú vlastné účtovníctvo.",
        "invest_text": [
            f"""V rokoch {wave[0]["year"]} až {last["year"]} minulo mesto na investície (v rozpočte sú to kapitálové výdavky) <strong>{eur_m(wave_inv, 1)}</strong>. Na kapitálových grantoch dostalo {eur_m(wave_grants, 1)} a jeho bankové úvery za ten čas narástli o <strong>{eur_m(wave_debt, 1)}</strong>. Hodnota rozostavaného majetku (účet 042) stúpla z {eur_m(min_loans["tangible_wip"], 1)} na {eur_m(last["tangible_wip"], 1)}.""",
            f"""Bežný rozpočet, z ktorého mesto a jeho školy platia prevádzku, skončil v roku {account["year"]} s prebytkom {eur_m(account["current_revenues"] - account["current_expenses"], 1)}. Na prevádzku si teda mesto v tomto roku požičiavať nemuselo.""",
        ],
        "result_text": f"""Celý rozpočet skončil v roku {account["year"]} so schodkom <strong>{eur_m(-results[-1]["result"], 1)}</strong>, najvyšším v rokoch {results[0]["year"]} až {results[-1]["year"]}. Dôvodom boli investície. Mesto schodok pokrylo z úverov ({eur_m(account["funded_by_loans"], 1)}), z rezervného fondu ({eur_m(account["funded_by_reserve"], 1)}) a z poplatku za rozvoj ({eur_m(account["funded_by_development_fee"], 1)}).""",
        "result_note": f"""Ide o súčet bežného a kapitálového rozpočtu po úprave podľa zákona, bez finančných operácií (napríklad prijatých úverov a splátok). Zdroj: {docs["controller_2025"]} (s. 6) a {docs["account_2025"]} (s. 35 až 38).""",
        "accounts_text": f"""{deficit_sentence} Ročné výnosy mesta od roku {first["year"]} narástli z {eur_m(first["revenues"], 1)} na {eur_m(last["revenues"], 1)}, náklady z {eur_m(first["expenses"], 1)} na {eur_m(last["expenses"], 1)}.""",
        "sources_text": f"""Dane tvoria {pct(last["tax_revenues"], last["revenues"], 0)} výnosov mesta. Najväčšou položkou nákladov sú transfery, najmä mestským školám a príspevkovým organizáciám ({pct(last["transfers_exp"], last["expenses"], 0)}). Mzdy a odvody zamestnancov mesta tvoria {pct(last["personnel"], last["expenses"], 0)} nákladov a služby {pct(last["services"], last["expenses"], 0)}.""",
        "taxes_text": [
            f"""Podiel na dani z príjmov posiela mestu štát. Daň z nehnuteľností si mesto určuje a vyberá samo. V roku 2019 na nej vybralo {eur_m(history_by_year[2019]["property_tax"], 1)}, o rok neskôr {eur_m(history_by_year[2020]["property_tax"], 1)}. Za rok {last["year"]} to bolo {eur_m(history_by_year[last["year"]]["property_tax"], 1)}.""",
            f"""Materské školy od januára 2025 financuje štát, ktorý preto obciam znížil podiel na dani z príjmov. Trnava z tejto dane dostala v roku 2025 o {eur_m(-account["income_tax_change"], 1)} menej, na materské školy jej však štát poslal {eur_m(account["kindergarten_grant"], 1)}. Veľkú časť týchto peňazí vo výnosoch samotného mesta nevidno. Výpadok na dani z príjmov je pritom väčší ako pokles všetkých výnosov mesta v roku 2025 ({eur_m(by_year[2024]["revenues"] - by_year[2025]["revenues"], 1)}).""",
        ],
        "taxes_note": f"""Peniaze, ktoré mesto naozaj dostalo, podľa portálu eGov. Rok {budget["year"]} je započítaný do {day(updated)}. Údaje o materských školách: {docs["account_2025"]} (s. 9).""",
        "budget_text": [
            f"""Na portáli eGov mesto priebežne zverejňuje, koľko z rozpočtu už prijalo a minulo. V roku {budget["year"]} {cap_change} plánované kapitálové výdavky z {eur_m(cap["approved"], 1)} na {eur_m(cap["amended"], 1)}. Do {day(updated)} z nich minulo {eur_m(cap["executed"], 1)} ({fmt_pct(cap["pct"], 1)}).""",
            f"""<strong>Rozdiel medzi príjmami a výdavkami na portáli nie je prebytok.</strong> Na portáli chýbajú výdavky {account["organisations_count"]} rozpočtových organizácií mesta, najmä škôl.{outside_portal} V roku {account["year"]} minuli rozpočtové organizácie {eur_m(account["organisations_expenses"], 1)}, z toho základné školy s materskými školami {eur_m(account["schools_expenses"], 1)}.""",
        ],
        "programs_text": f"""Sumy sú súčtom bežných a kapitálových výdavkov, pod každou je uvedené, koľko z nej tvoria investície. Najviac mesto počas roka znížilo výdavky programu {escape(cut_program["name"])}, z {eur_m(cut_program["approved"], 1)} na {eur_m(cut_program["amended"], 1)}. V programe Školstvo a vzdelávanie nie sú rozpočty škôl s vlastným IČO.""",
        "budget_note": f"""Percentá ukazujú, akú časť upraveného rozpočtu mesto už minulo. Zdroj: <a href="{BUDGET_URL}">programový rozpočet na portáli eGov mesta Trnava</a>, stiahnuté {day(updated)}.""",
        "watch_text": f"""Osobné náklady samotného mesta, teda mzdy a odvody jeho zamestnancov, boli v roku {last["year"]} o {fmt_pct(personnel_growth * 100, 0)} vyššie ako v roku {first["year"]}. Ceny na Slovensku za ten čas vzrástli o {fmt_pct(price_growth * 100, 0)}. Po odpočítaní inflácie tak osobné náklady stúpli o {fmt_pct(((1 + personnel_growth) / (1 + price_growth) - 1) * 100, 0)}.""",
        "watch_note": f"""Rezervný fond, pohľadávky a záväzky po splatnosti: {docs["account_2025"]} (s. 38, 43 a 44) a {docs["controller_2025"]} (s. 13). Inflácia: harmonizovaný index spotrebiteľských cien, Eurostat.""",
        "companies_text": f"""V tabuľke sú všetky príspevkové organizácie mesta, Zariadenie pre seniorov a všetky firmy, v ktorých má mesto podiel. {loss_sentence} Bankové úvery majú {borrowers}. Sumy platia za celú firmu, aj keď mesto vlastní len jej časť.""",
        "group_text": f"""Konsolidovaná závierka spočítava hospodárenie mesta, jeho škôl, organizácií a firiem, ktoré mesto vlastní celé. Z firiem, v ktorých má mesto len časť, sa do nej počíta iba hodnota podielu. V roku {last["year"]} boli konsolidované výnosy <strong>{eur_m(kons_by_year[last["year"]]["revenues"], 1)}</strong> (samotné mesto malo {eur_m(last["revenues"], 1)}) a konsolidovaný majetok mal hodnotu <strong>{eur_m(kons_by_year[last["year"]]["assets"], 1)}</strong>.""",
        "group_note": "Z mestských škôl s vlastným IČO je v tabuľke firiem a organizácií len ZUŠ M. Schneidera-Trnavského. Výdavky ostatných škôl uvádzame v časti o plnení rozpočtu. Po kliknutí na názov firmy alebo organizácie sa otvoria jej závierky v RÚZ.",
        "cards": [
            (
                f"""Osobné náklady mesta ({last["year"]})""",
                f"""{eur_m(last["personnel"], 1)}""",
                f"""O rok skôr {eur_m(prev["personnel"], 1)}, v roku {first["year"]} to bolo {eur_m(first["personnel"], 1)}. Spolu s mestskými školami, organizáciami a firmami je to {eur_m(kons_by_year[last["year"]]["personnel"], 1)}.""",
            ),
            (
                f"""Vybrané pokuty a penále ({now["year"]}, do {day(updated)})""",
                f"""{eur_k(now["fines"])}""",
                f"""Za celý rok {history[-2]["year"]} to bolo {eur_k(history[-2]["fines"])}, o rok skôr {eur_k(history[-3]["fines"])}.""",
            ),
            (
                f"""Neuhradené faktúry od dodávateľov ({last["year"]})""",
                f"""{eur_k(last["suppliers_payable"])}""",
                f"""O rok skôr {eur_m(prev["suppliers_payable"], 2)}{f". Nižšia bola táto suma naposledy v roku {lowest_payables_since}" if lowest_payables_since else ""}. Na konci roka {account["year"]} mesto nemalo žiadne záväzky po splatnosti.""",
            ),
            (
                f"""Dlhy voči mestu po splatnosti ({account["year"]})""",
                f"""{eur_m(account["overdue_receivables"], 1)}""",
                f"""O rok skôr {eur_m(account["overdue_receivables_previous"], 1)}. Najväčšiu časť, {eur_m(account["overdue_property_tax"], 1)}, tvorí nezaplatená daň z nehnuteľností. Viac ako polovicu z nej dlhujú firmy v konkurze, reštrukturalizácii alebo likvidácii.""",
            ),
            (
                f"""Rezervný fond na konci roka {account["year"]}""",
                f"""{eur_m(account["reserve_fund_end"], 1)}""",
                f"""O rok skôr v ňom bolo {eur_m(account["reserve_fund_start"], 1)}. V roku 2025 z neho mesto platilo splátky úverov, investície a opravy.""",
            ),
            (
                f"""Výnosy budúcich období ({last["year"]})""",
                f"""{eur_m(last["deferred_grants"], 1)}""",
                "Sú to najmä investičné dotácie z EÚ a od štátu. Mesto ich do výnosov účtuje postupne, počas životnosti stavieb (účet 384).",
            ),
        ],
        "method": [
            f"""<strong>Účtovná závierka a rozpočet.</strong> Výnosy, náklady, úvery a majetok za roky {first["year"]} až {last["year"]} sú zo závierok v <a href="{REGISTER}">Registri účtovných závierok MF SR</a>. Výnosy a náklady sa v nich účtujú do roka, s ktorým súvisia, aj keď sa platilo inokedy, a patria k nim aj odpisy. Rozpočty, dane, pokuty a investície za roky {history[0]["year"]} až {budget["year"]} sú z portálu eGov. Ten zachytáva peniaze, ktoré samotné mesto bez škôl naozaj prijalo a zaplatilo. Sumy z týchto dvoch zdrojov sa preto nedajú priamo porovnávať.""",
            f"""<strong>Bankové úvery a zákonný dlh.</strong> Bankové úvery sú súčtom účtov 461, 221, 231 a 232 v súvahe. V rokoch 2020 až 2022 malo mesto navyše návratnú finančnú výpomoc od štátu {eur_m(by_year[2021]["state_loans"], 1)}, ktorú do bankových úverov nepočítame. Zákonný dlh preberáme z dokumentov mesta. Patrí doň aj táto výpomoc a dodávateľské úvery.""",
            "<strong>Investície.</strong> Kapitálové výdavky sú peniaze, ktoré mesto v danom roku podľa portálu eGov naozaj zaplatilo. Nie sú v nich kapitálové výdavky škôl (0,1 mil. € v roku 2025).",
            "<strong>Pokuty.</strong> Uvádzame príjem z rozpočtovej položky 222, teda zaplatené pokuty. Uložené, ale nezaplatené pokuty v ňom nie sú.",
            "<strong>Úver na obyvateľa.</strong> Bankové úvery k 31. decembru delíme počtom obyvateľov s trvalým pobytom v Trnave. Ten zverejňuje mesto medzi otvorenými dátami.",
        ],
        "description": "Koľko Trnava dlhuje bankám, koľko investuje, odkiaľ má peniaze a ako hospodária mestské firmy. Všetko z oficiálnych údajov.",
        "revenues": {
            "tax_revenues": ("Výnosy z daní", "podiel na dani z príjmov, daň z nehnuteľností a miestne dane"),
            "other_rev": ("Ostatné prevádzkové a finančné výnosy", "nájomné, predaj majetku, pokuty, dividendy"),
            "transfers_rev": ("Transfery a odvody škôl", "dotácie od štátu a z fondov, príjmy, ktoré odviedli mestské školy"),
            "fee_revenues": ("Výnosy z poplatkov", "poplatky za komunálny odpad, správne a miestne poplatky"),
        },
        "expenses": {
            **expenses(c),
            "transfers_exp": ("Transfery organizáciám a školám", "mestské školy a organizácie, dopravca MHD, kluby"),
            "other_exp": ("Ostatné náklady a úroky", f"z toho úroky z úverov {eur_k(last['interest_exp'])}"),
        },
        "budget_revenue_total": "Príjmy mesta spolu",
        "budget_total": "Výdavky mesta spolu (bez škôl)",
        "sources": f"""<a href="{REGISTER}">Register účtovných závierok MF SR (mesto Trnava, IČO 00313114, a mestské organizácie)</a> a <a href="https://egov.trnava.sk/default.aspx?NavigationState=1100:0:">otvorené dáta a portál eGov mesta Trnava</a>""",
    }
