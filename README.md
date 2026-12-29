# rozpocty

Pages about the budget, debt and accounts of Slovak cities, one for every city, and an
overview that compares the regional capitals. All of them from official records.
All eight regional capitals have a page.

You need Python 3.11 or newer and no third-party packages.

```bash
python update.py                   # collect the data of all cities
python cities/trnava/collect.py    # or of one city
python build.py                    # write the pages to site/
python -m unittest discover tests
python -m http.server -d site
```

`--stored` recalculates the data from the cached files in `data/raw/` without downloads.
When a city fails, its last valid `finance.json` stays and the other cities go on.

## Layout

| Path | What it does |
|---|---|
| `cities/<city>/collect.py` | collects the data of one city and writes its `finance.json` |
| `cities/<city>/official.json` | figures typed in from PDF documents, with document and page |
| `cities/<city>/page.py` | settings and sentences that are true for this city only |
| `common/register.py` | statements from the [register](https://www.registeruz.sk/), the same for every city |
| `common/checks.py` | checks that every city must pass |
| `common/official.py` | budget of the current year typed in from PDF documents |
| `common/texts.py` | texts that are true for any city |
| `common/charts.py` | number formats, charts and tables |
| `compare.py` | compares the regional capitals and loads inflation, writes `data/comparison.json` |
| `data/official.json` | debt ratio by law of the regional capitals, typed in from a report of the Supreme Audit Office |
| `build.py` | draws all pages |

## Add a city

1. Create `cities/<city>/` with an empty `__init__.py`. Use `_` instead of `-` in the name.
2. Write `official.json`: the documents, the statutory debt ratio and what else the city
   publishes only in PDF.
3. Write `collect.py`. It must give `write_finance` these parts: `individual`,
   `consolidated`, `limits` (statutory debt ratio by year) and `history` (`income_tax`,
   `property_tax`, `capital_expenses` and `capital_grants` by year). `budget`, `results`,
   `fines` and `entities` are optional, the page leaves their sections out.
4. Write `page.py` with `CITY` and `texts(c)`. `texts` can return `{}`, the page then has
   only the shared texts. The names of the texts are in `common/texts.py`.
5. If the city is not a regional capital, add it to `CITIES` in `compare.py`.

The links between the pages and the overview are made by `build.py`. When another of our sites has
a page about the city, add it to `HOUSING` or `SPENDING` there. The footer never lists cities.

## Differences between the cities

- **Debt.** All cities show the debt by law. It differs from the bank loans in the balance
  sheet by repayable aid from the state, supplier loans, loans for EU projects, a housing loan
  or accrued interest. Bratislava leaves out a loan of the National Development Fund II.
  Košice includes a loan for roads that the balance sheet does not have among bank loans, so
  it is higher than in the comparison of cities. `official.json` of every city names the
  differences and `check_official` rejects any other.
- **Ratio by law.** Košice did not publish it for 2014 and 2017 and Nitra for 2014 to 2019, so it
  is calculated. Žilina left a supplier loan out in 2016 and 2017, its page adds it and quotes the
  published ratios too. Trnava left a supplier loan out in 2023, its page uses the ratio of the
  city controller and quotes the published one.
- **Provisions.** Bratislava cancels and creates them again every year, which adds the same
  money to revenues and expenses. Banská Bystrica did it up to 2018. Their pages leave them out
  (`without_provisions`). The comparison of cities leaves them out for all.
- **Budget.** The portal of Trnava shows the city without its schools. The documents of
  the other cities include them.
- **Names.** The shared sentences have feminine verbs. The pages of Košice, Prešov and Trenčín
  replace them.
- **Boroughs.** Bratislava and Košice have boroughs with their own accounts, so
  their ratios in the comparison are only roughly comparable. The page of Trnava says so.

## Design

`site/samosprava.css`, `site/theme.js`, `site/report.js`, `site/logo/` and `site/fonts/`
are copies from the shared `design` repository. `site/style.css` holds only what
these pages add.

## Privacy

Only statements of organisations and totals of budgets are published. Item rows of the
budget portal of Trnava can name persons, so `collect.py` drops them before it saves a
file. `data/raw/` is ignored by git and must never be committed.
