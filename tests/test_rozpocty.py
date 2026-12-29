import copy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import build  # noqa: E402
import compare  # noqa: E402
from cities.banska_bystrica import collect as banska_bystrica  # noqa: E402
from cities.bratislava import collect as bratislava  # noqa: E402
from cities.kosice import collect as kosice  # noqa: E402
from cities.nitra import collect as nitra  # noqa: E402
from cities.presov import collect as presov  # noqa: E402
from cities.trencin import collect as trencin  # noqa: E402
from cities.trnava import collect as trnava  # noqa: E402
from cities.zilina import collect as zilina  # noqa: E402
from common import charts, checks, official as typed, register  # noqa: E402

COMPARISON = build.load(ROOT / "data" / "comparison.json")


def city(name: str) -> tuple[dict, dict]:
    folder = ROOT / "cities" / name
    return build.load(folder / "finance.json"), build.load(folder / "official.json")


class EveryCity(unittest.TestCase):
    def test_data_pass_the_checks(self) -> None:
        for folder in build.city_modules():
            with self.subTest(city=folder.name):
                checks.check_finance(build.load(folder / "finance.json"))

    def test_debt_on_the_page_agrees_with_the_comparison(self) -> None:
        peers = {c["slug"]: c for c in COMPARISON["peers"]["cities"]}
        for folder, module in build.city_modules().items():
            with self.subTest(city=folder.name):
                rows = {r["year"]: r for r in build.load(folder / "finance.json")["individual"]}
                row = rows[COMPARISON["peers"]["year"]]
                self.assertAlmostEqual(row["bank_loans"] + row["state_loans"], peers[module.CITY.slug]["debt"], places=1)

    def test_legal_ratio_on_the_overview_agrees_with_the_page(self) -> None:
        peers = {c["slug"]: c for c in COMPARISON["peers"]["cities"]}
        for folder, module in build.city_modules().items():
            with self.subTest(city=folder.name):
                limits = {r["year"]: r["debt_pct"] for r in build.load(folder / "finance.json")["limits"]}
                self.assertAlmostEqual(limits[COMPARISON["peers"]["year"]], peers[module.CITY.slug]["legal_pct"], delta=0.051)

    def test_invalid_data_do_not_replace_the_last_valid_file(self) -> None:
        finance, _ = city("trnava")
        finance["individual"][-1]["revenues"] += 1000
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "finance.json"
            path.write_text("last valid", encoding="utf-8")
            with self.assertRaises(checks.Rejected):
                register.write_finance(Path(folder), finance)
            self.assertEqual(path.read_text(encoding="utf-8"), "last valid")

    def test_missing_year_is_rejected(self) -> None:
        finance, _ = city("trnava")
        del finance["individual"][3], finance["consolidated"][3]
        with self.assertRaises(checks.Rejected):
            checks.check_finance(finance)


class Pages(unittest.TestCase):
    def test_main_figures(self) -> None:
        expected = {
            "bratislava": ("232,2\u00a0mil.", "45,91\u00a0%", "457,6\u00a0mil.", "Dopravný podnik Bratislava", "../trnava/"),
            "kosice": ("67,2\u00a0mil.", "24,00\u00a0%", "92,2\u00a0mil.", "Dopravný podnik mesta Košice", "../bratislava/"),
            "trnava": ("27,3\u00a0mil.", "31,19\u00a0%", "STEFE Trnava, s. r. o.", "Revitalizácia verejných priestranstiev", "../bratislava/"),
            "nitra": ("15,6\u00a0mil.", "13,50\u00a0%", "28,3\u00a0mil.", "Nitrianska teplárenská spoločnosť", "../zilina/"),
            "trencin": ("17,8\u00a0mil.", "23,57\u00a0%", "30,8\u00a0mil.", "Trenčianska parkovacia spoločnosť", "../nitra/"),
            "zilina": ("24,5\u00a0mil.", "22,26\u00a0%", "29,6\u00a0mil.", "Dopravný podnik mesta Žiliny", "../presov/"),
            "banska-bystrica": ("20,1\u00a0mil.", "20,40\u00a0%", "23,7\u00a0mil.", "Dopravný podnik mesta Banská Bystrica", "../trencin/"),
            "presov": ("35,8\u00a0mil.", "31,41\u00a0%", "33,7\u00a0mil.", "FUTBAL TATRAN ARÉNA", "../banska-bystrica/"),
        }
        modules = {m.CITY.slug: m for m in build.city_modules().values()}
        names = {slug: m.CITY.genitive for slug, m in modules.items()}
        for name, figures in expected.items():
            html = build.render_city(modules[name].CITY, *city(name.replace("-", "_")), COMPARISON, modules[name].texts, names)
            for figure in figures:
                with self.subTest(city=name, figure=figure):
                    self.assertIn(figure, html)

    def test_new_city_needs_no_texts_and_no_budget(self) -> None:
        finance, official = city("trnava")
        for part in ("budget", "results", "fines", "entities"):
            del finance[part]
        base = next(m.CITY for m in build.city_modules().values() if m.CITY.slug == "trnava")
        html = build.render_city(base, finance, {"documents": {}}, COMPARISON, lambda c: {}, {"trnava": "Trnavy"})
        self.assertIn("Dlh Trnavy v roku", html)
        for heading in ("Plnenie rozpočtu", "Prebytok alebo schodok", "Organizácia alebo firma"):
            self.assertNotIn(heading, html)
        self.assertNotIn("None", html)

    def test_preposition_follows_the_spoken_number(self) -> None:
        for number in ("4,2", "6,1", "16,4", "41,7", "64\u00a0735", "70", "157,3", "440\u00a0948"):
            self.assertEqual(build.out_of(f"z {number} na"), f"zo {number} na")
        for number in ("1,4", "3,4", "15,7", "23", "50,7", "80\u00a0386", "209,1", "1\u00a0400"):
            self.assertEqual(build.out_of(f"zo {number} na"), f"z {number} na")

    def test_overview_leaves_out_legal_ratios_of_another_year(self) -> None:
        legal = build.load(ROOT / "data" / "official.json")["legal_debt"]
        self.assertIn("Ukazovateľ podľa zákona", build.render_overview(COMPARISON, []))
        cities = [{k: v for k, v in c.items() if k != "legal_pct"} for c in COMPARISON["peers"]["cities"]]
        newer = {**COMPARISON, "peers": {"year": legal["year"] + 1, "cities": cities}}
        compare.add_legal_debt(newer["peers"], legal)
        self.assertNotIn("Ukazovateľ podľa zákona", build.render_overview(newer, []))

    def test_overview_links_every_regional_capital(self) -> None:
        cities = [(m.CITY, build.load(folder / "finance.json")) for folder, m in build.city_modules().items()]
        html = build.render_overview(COMPARISON, cities)
        for peer in COMPARISON["peers"]["cities"]:
            with self.subTest(city=peer["slug"]):
                # headline figure and name in the chart
                self.assertEqual(html.count(f'href="{peer["slug"]}/"'), 2)

    def test_the_footer_does_not_grow_with_the_number_of_cities(self) -> None:
        cities = [m.CITY for m in build.city_modules().values()]
        for city_ in cities:
            footer = build.footer_links(city_)
            with self.subTest(city=city_.slug):
                self.assertFalse([other.slug for other in cities if f'href="../{other.slug}/"' in footer])
                self.assertIn('href="../"', footer)
                self.assertIn(f"byvanie/{city_.slug}/", footer)
                self.assertEqual(f"{city_.slug}-crzp/" in footer, city_.slug in ("bratislava", "trnava"))

    def test_millions_are_rounded_half_up(self) -> None:
        self.assertEqual(charts.eur_m(715_000, 2), "0,72\u00a0mil.\u00a0€")
        self.assertEqual(charts.eur_m(-1_250_000, 1), "−1,3\u00a0mil.\u00a0€")
        self.assertEqual(charts.bar_label(1_250_000, 1, signed=True), "+1,3")

    def test_misspelled_text_is_reported(self) -> None:
        finance, official = city("trnava")
        base = next(m.CITY for m in build.city_modules().values() if m.CITY.slug == "trnava")
        with self.assertRaises(ValueError):
            build.render_city(base, finance, official, COMPARISON, lambda c: {"debt_txt": ""}, {})


class Bratislava(unittest.TestCase):
    def setUp(self) -> None:
        self.finance, self.official = city("bratislava")

    def test_loans_of_companies_explain_the_consolidated_loans(self) -> None:
        own, group = self.finance["individual"][-1], self.finance["consolidated"][-1]
        companies = sum(e["bank_loans"] for e in self.finance["entities"])
        self.assertAlmostEqual(own["bank_loans"] + companies, group["bank_loans"], delta=100)

    def test_wrong_debt_ratio_is_rejected(self) -> None:
        bratislava.check_official(self.official, self.finance["individual"], {})
        self.official["statutory_debt"]["rows"][-1]["debt_pct"] = 41.34
        with self.assertRaises(checks.Rejected):
            bratislava.check_official(self.official, self.finance["individual"], {})

    def test_budget_different_from_open_data_is_rejected(self) -> None:
        with self.assertRaises(checks.Rejected):
            bratislava.check_official(self.official, self.finance["individual"], {2025: {"current_revenues": 561610891.0}})

    def test_program_that_does_not_add_up_is_rejected(self) -> None:
        self.official["budget"]["programs"][0]["capital"]["executed"] += 1000
        with self.assertRaises(checks.Rejected):
            typed.build_budget(self.official)


class Kosice(unittest.TestCase):
    def setUp(self) -> None:
        self.finance, self.official = city("kosice")

    def test_loans_of_controlled_companies_explain_the_consolidated_loans(self) -> None:
        own, group = self.finance["individual"][-1], self.finance["consolidated"][-1]
        companies = sum(e["bank_loans"] for e in self.finance["entities"] if e["name"] != "NTC Košice, a. s.")
        self.assertAlmostEqual(own["bank_loans"] + companies, group["bank_loans"], delta=100)

    def test_wrong_debt_or_ratio_is_rejected(self) -> None:
        kosice.check_official(self.official, self.finance["individual"])
        for field, value in (("debt_pct", 25.0), ("other_loans", 0)):
            wrong = copy.deepcopy(self.official)
            wrong["statutory_debt"]["rows"][-1][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(checks.Rejected, "2025"):
                kosice.check_official(wrong, self.finance["individual"])

    def test_budget_with_a_planned_surplus_has_own_totals_for_each_side(self) -> None:
        budget = typed.build_budget(self.official)
        self.assertEqual(budget["revenues"]["total"]["approved"] - budget["expenses"]["total"]["approved"], 2_000_000)
        self.official["budget"]["totals"]["expenses"]["approved"] += 2_000_000
        with self.assertRaises(checks.Rejected):
            typed.build_budget(self.official)


class DebtByLaw(unittest.TestCase):
    """The cities whose debt by law is typed in from their documents and checked against the balance sheet."""

    CITIES = {"banska_bystrica": banska_bystrica, "nitra": nitra, "presov": presov, "trencin": trencin, "zilina": zilina}

    def test_wrong_debt_or_ratio_is_rejected(self) -> None:
        for name, module in self.CITIES.items():
            finance, official = city(name)
            module.check_official(official, finance["individual"])
            for i, row in enumerate(official["statutory_debt"]["rows"]):
                for field, change in (("debt", 50_000), ("debt_pct", 0.5)):
                    wrong = copy.deepcopy(official)
                    wrong["statutory_debt"]["rows"][i][field] += change
                    with self.subTest(city=name, year=row["year"], field=field), self.assertRaisesRegex(checks.Rejected, str(row["year"])):
                        module.check_official(wrong, finance["individual"])

    def test_debt_that_differs_from_the_balance_sheet_is_rejected(self) -> None:
        for name, module in self.CITIES.items():
            finance, official = city(name)
            for i, row in enumerate(finance["individual"]):
                wrong = copy.deepcopy(finance["individual"])
                wrong[i]["bank_loans"] += 50_000
                with self.subTest(city=name, year=row["year"]), self.assertRaisesRegex(checks.Rejected, str(row["year"])):
                    module.check_official(official, wrong)

    def test_loans_of_controlled_companies_explain_the_consolidated_loans(self) -> None:
        not_controlled = {
            "banska_bystrica": {"STEFE Banská Bystrica, a. s.", "Dopravný podnik mesta Banská Bystrica, a. s.", "Dom kultúry BB, s. r. o."},
            "nitra": set(),
            # The city controls FC TATRAN, but its loan of 825 euros is not in the consolidated table
            "presov": {"SPRAVBYTKOMFORT, a. s., Prešov", "FC TATRAN Prešov, a. s."},
            "trencin": {"Trenčianske vodárne a kanalizácie, a. s."},
            "zilina": {
                "Severoslovenské vodárne a kanalizácie, a. s.",
                "Žilinské komunikácie, a. s.",
                "Integrovaná doprava Žilinského a Trenčianskeho kraja, s. r. o.",
            },
        }
        # Two car loans of companies of Prešov that are not bank loans in their own statements
        car_loans = {"presov": 22_972.16}
        for name, left_out in not_controlled.items():
            with self.subTest(city=name):
                finance, _ = city(name)
                self.assertLessEqual(left_out, {e["name"] for e in finance["entities"]})
                own, group = finance["individual"][-1], finance["consolidated"][-1]
                companies = sum(e["bank_loans"] for e in finance["entities"] if e["name"] not in left_out)
                self.assertAlmostEqual(own["bank_loans"] + companies + car_loans.get(name, 0), group["bank_loans"], delta=100)


class Trnava(unittest.TestCase):
    def budget_rows(self, police: str = "200,00 €") -> list[list[str]]:
        row = lambda *cells: [*cells[:-1], cells[-1], cells[-1], cells[-1], "100,00 %"]
        return [
            row("Celkom", "500,00 €"),
            row("Bežné príjmy", "500,00 €"),
            row("", "111", "Daň z príjmov fyzickej osoby", "500,00 €"),
            row("Kapitálové príjmy", "0,00 €"),
            row("Finančné operácie príjmy", "0,00 €"),
            row("Celkom", "300,00 €"),
            row("Bežné výdavky", "0,00 €"),
            row("Kapitálové výdavky", "300,00 €"),
            row("PROGRAM 1: Doprava", "100,00 €"),
            row("", "1", "Miestne komunikácie", "100,00 €"),
            row("PROGRAM 5: Mestská polícia", "200,00 €"),
            row("", "", "", police),
            row("Finančné operácie výdavky", "0,00 €"),
            row("Príjmy – Výdavky", "200,00 €"),
        ]

    def test_program_without_subprograms_is_listed(self) -> None:
        budget = trnava.parse_budget(2026, self.budget_rows())
        self.assertEqual(
            [(s["name"], s["executed"]) for s in budget["capital_items"]],
            [("Mestská polícia", 200.0), ("Miestne komunikácie", 100.0)],
        )

    def test_budget_that_does_not_add_up_is_rejected(self) -> None:
        with self.assertRaises(checks.Rejected):
            trnava.parse_budget(2026, self.budget_rows(police="150,00 €"))

    def test_item_rows_with_names_are_dropped(self) -> None:
        cells = lambda n: "<tr>" + "<td>1,00 €</td>" * n + "</tr>"
        self.assertEqual([len(r) for r in trnava.egov_rows(cells(5) + cells(7) + cells(9))], [5, 7])

    def test_wrong_debt_ratio_is_rejected(self) -> None:
        finance, official = city("trnava")
        history = [
            {"year": r["year"] - 1, "current_revenues": r["base"] - 3_000_000} for r in official["statutory_debt"]["rows"]
        ]
        official = copy.deepcopy(official)
        official["statutory_debt"]["rows"][-1]["debt_pct"] = 38.7
        with self.assertRaisesRegex(checks.Rejected, "debt ratio 2025"):
            trnava.check_official(official, finance["individual"], history)


if __name__ == "__main__":
    unittest.main()
