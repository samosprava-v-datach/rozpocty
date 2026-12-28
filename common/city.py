"""What build.py needs to know about a city, and the figures its texts can use."""

from dataclasses import dataclass, field
from datetime import date
from html import escape
from types import SimpleNamespace


@dataclass(frozen=True)
class City:
    slug: str
    name: str  # mesto Trnava
    genitive: str  # rozpočet Trnavy
    ico: str
    ruz_id: int
    debt_word: str = "Dlh"  # what finance.json has in "debt"
    decimals: int = 1  # decimal places of millions above the columns
    # Leave provisions out of revenues and expenses. For cities that cancel and create them again
    # every year, which would hide how the revenues change.
    without_provisions: bool = False
    group_columns: tuple[str, ...] = ("bank_loans", "assets", "cash")
    fines_name: str = "Zaplatené pokuty"
    fines_in_thousands: bool = False
    items_name: str = "Program"  # what a row of the table of investments is
    peers_left_out: tuple[str, ...] = field(default=())


def context(city: City, finance: dict, official: dict, comparison: dict) -> SimpleNamespace:
    indiv = []
    for r in finance["individual"]:
        skip = city.without_provisions
        indiv.append(
            {
                **r,
                "rev_net": r["revenues"] - (r["provisions_rev"] if skip else 0),
                "exp_net": r["expenses"] - (r["provisions_exp"] if skip else 0),
                "other_rev": r["other_rev"] + (0 if skip else r["provisions_rev"]),
                "worn": r["asset_depreciation"] if skip else r["depreciation"],
            }
        )
    first, last = indiv[0], indiv[-1]
    prices = {int(year): value for year, value in comparison["prices"].items()}
    peers = [c for c in comparison["peers"]["cities"] if c["slug"] not in city.peers_left_out]
    budget = finance.get("budget")
    return SimpleNamespace(
        city=city,
        updated=date.fromisoformat(finance["updated"]),
        indiv=indiv,
        by_year={r["year"]: r for r in indiv},
        kons_by_year={r["year"]: r for r in finance["consolidated"]},
        first=first,
        last=last,
        prev=indiv[-2],
        limits=finance["limits"],
        legal=finance["limits"][-1],
        history=finance["history"],
        history_by_year={r["year"]: r for r in finance["history"]},
        results=finance.get("results") or [],
        fines={int(year): value for year, value in (finance.get("fines") or {}).items()},
        budget=budget,
        until=date.fromisoformat(budget["until"]) if budget else None,
        entities=finance.get("entities") or [],
        account=official.get("account", {}),
        official=official,
        docs={
            k: f"<a href=\"{escape(d['url'])}\" target=\"_blank\" rel=\"noopener\">{escape(d['title'])}</a>"
            for k, d in official["documents"].items()
        },
        price_growth=prices[last["year"]] / prices[first["year"]] - 1,
        personnel_growth=last["personnel"] / first["personnel"] - 1,
        peers=peers,
        peers_year=comparison["peers"]["year"],
        own_peer=next(c for c in peers if c["slug"] == city.slug),
        peer_rank=[c["slug"] for c in peers].index(city.slug) + 1,
    )
