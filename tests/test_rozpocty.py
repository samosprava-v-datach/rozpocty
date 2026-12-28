import copy
from dataclasses import replace
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import build  # noqa: E402
from cities.bratislava import collect as bratislava  # noqa: E402
from cities.trnava import collect as trnava  # noqa: E402
from common import checks, register  # noqa: E402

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
            "trnava": ("26,9\u00a0mil.", "31,19\u00a0%", "STEFE Trnava, s. r. o.", "Revitalizácia verejných priestranstiev", "../bratislava/"),
        }
        modules = {m.CITY.slug: m for m in build.city_modules().values()}
        names = {slug: m.CITY.genitive for slug, m in modules.items()}
        for name, figures in expected.items():
            html = build.render_city(modules[name].CITY, *city(name), COMPARISON, modules[name].texts, names)
            for figure in figures:
                with self.subTest(city=name, figure=figure):
                    self.assertIn(figure, html)

    def test_new_city_needs_no_texts_and_no_budget(self) -> None:
        finance, official = city("trnava")
        for part in ("budget", "results", "fines", "entities"):
            del finance[part]
        base = next(m.CITY for m in build.city_modules().values() if m.CITY.slug == "trnava")
        html = build.render_city(replace(base, debt_word="Dlh"), finance, {"documents": {}}, COMPARISON, lambda c: {}, {"trnava": "Trnavy"})
        self.assertIn("Dlh Trnavy v roku", html)
        for heading in ("Plnenie rozpočtu", "Prebytok alebo schodok", "Organizácia alebo firma"):
            self.assertNotIn(heading, html)
        self.assertNotIn("None", html)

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
            bratislava.build_budget(self.official)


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
