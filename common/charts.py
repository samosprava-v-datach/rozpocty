"""Slovak number formats, charts and tables. The same for every city."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from html import escape


def millions(value: float, decimals: int) -> Decimal:
    """Rounded half up. 715 000 is 0.72 million, a float gives 0.71."""
    return (Decimal(str(value)) / 1_000_000).quantize(Decimal(1).scaleb(-decimals), ROUND_HALF_UP)


def eur(value: float, decimals: int = 0) -> str:
    sign = "−" if value < 0 else ""
    body = f"{abs(value):,.{decimals}f}".replace(",", "\u00a0").replace(".", ",")
    return f"{sign}{body}\u00a0€"


def eur_m(value: float, decimals: int = 1, signed: bool = False) -> str:
    prefix = "+" if signed and value > 0 else "−" if value < 0 else ""
    body = f"{abs(millions(value, decimals)):,}".replace(",", "\u00a0").replace(".", ",")
    return f"{prefix}{body}\u00a0mil.\u00a0€"


def eur_k(value: float, signed: bool = False) -> str:
    k = round(value / 1_000)
    prefix = "+" if signed and k > 0 else "−" if k < 0 else ""
    body = f"{abs(k):,}".replace(",", "\u00a0")
    return f"{prefix}{body}\u00a0tis.\u00a0€"


def pct(part: float, total: float, decimals: int = 1) -> str:
    if not total:
        return "0\u00a0%"
    return f"{part / total * 100:.{decimals}f}".replace(".", ",") + "\u00a0%"


def fmt_pct(value: float, decimals: int = 1) -> str:
    return f"{value:.{decimals}f}".replace(".", ",") + "\u00a0%"


def day(value: date) -> str:
    return f"{value.day}.\u00a0{value.month}.\u00a0{value.year}"


def table(head: list[str], rows: list[list[str]], summary: str = "Čísla v tabuľke") -> str:
    body = "".join(
        f"<tr><th scope=\"row\">{r[0]}</th>{''.join(f'<td>{c}</td>' for c in r[1:])}</tr>"
        for r in rows
    )
    return (
        f"<details><summary>{escape(summary)}</summary><div class=\"scroll\">"
        f"<table class=\"numbers\"><thead><tr>{''.join(f'<th>{h}</th>' for h in head)}</tr></thead>"
        f"<tbody>{body}</tbody></table></div></details>"
    )


def columns(
    rows: list[dict],
    label: str,
    low: bool = False,
    max_override: float | None = None,
    limits: tuple[tuple[float, str], ...] = (),
) -> str:
    """Bar chart with optional diverging zero line and dashed threshold lines."""
    min_v = min([0.0] + [p[1] for r in rows for p in r["parts"]])
    max_v = max([0.0] + [p[2] for r in rows for p in r["parts"]])
    if max_override is not None:
        max_v = max(max_v, max_override)
    span = max_v - min_v or 1.0
    pos = lambda v: f"{(v - min_v) / span * 100:.2f}%"
    items = []
    for r in rows:
        bars = "".join(
            f"<i class=\"{c}\" style=\"bottom:{pos(a)};height:{(b - a) / span * 100:.2f}%\"></i>"
            for c, a, b in r["parts"]
        )
        val_html = f"<span class=\"val\">{escape(r['val'])}</span>" if r.get("val") else ""
        yr = str(r["year"])
        items.append(
            f"<li title=\"{escape(r['title'])}\">{val_html}"
            f"<span class=\"plot\">{bars}</span>"
            f"<span class=\"year\"><span>{yr[:2]}</span>{yr[2:]}</span></li>"
        )
    zero = f"<span class=\"zero\" style=\"--zero:{(0.0 - min_v) / span:.4f}\"></span>" if min_v < 0 else ""
    lim_html = "".join(
        f"<span class=\"limit\" style=\"--at:{(value - min_v) / span:.4f}\"><span>{escape(text)}</span></span>"
        for value, text in limits
    )
    cls = "chart low" if low else "chart"
    return f"<div class=\"{cls}\" role=\"img\" aria-label=\"{escape(label)}\">{zero}{lim_html}<ol>{''.join(items)}</ol></div>"


def breakdown_bars(items: list[tuple[str, float, str]], total: float, fill_cls: str = "a") -> str:
    top = max((v for _, v, _ in items), default=1.0) or 1.0
    rows = []
    for name, amount, sub in items:
        width = max(amount, 0.0) / top * 100
        sub_html = f"<span class=\"sub\">{escape(sub)}</span>" if sub else ""
        rows.append(
            f"<li><span>{escape(name)}{sub_html}</span>"
            f"<span class=\"track\"><i class=\"{fill_cls}\" style=\"width:{width:.1f}%\"></i></span>"
            f"<b>{eur_m(amount, 1)}<span class=\"sub\">{pct(amount, total, 0)}</span></b></li>"
        )
    return f"<ul class=\"bars\">{''.join(rows)}</ul>"


def budget_list(section: dict, items: list[tuple[str, str]]) -> str:
    rows = []
    for key, label in items:
        r = section[key]
        bar_w = min(max(r["pct"], 0.0), 100.0)
        rows.append(
            "<li>"
            f"<div class=\"budget-head\"><span>{escape(label)}</span><b>{eur_m(r['executed'], 1)} ({fmt_pct(r['pct'], 1)})</b></div>"
            f"<div class=\"track\"><i class=\"a\" style=\"width:{bar_w:.1f}%\"></i></div>"
            f"<div class=\"budget-meta\"><span>Schválené: {eur_m(r['approved'], 1)}</span><span>Po úprave: {eur_m(r['amended'], 1)}</span></div>"
            "</li>"
        )
    return f"<ul class=\"budget-rows\">{''.join(rows)}</ul>"


def signed_num(value: float) -> str:
    return f"<span class=\"{'neg-num' if value < 0 else 'pos-num'}\">{eur(value)}</span>"


def bar_label(value: float, decimals: int, signed: bool = False) -> str:
    return f"{millions(value, decimals):{'+' if signed else ''}}".replace("-", "−").replace(".", ",")


def paragraphs(text: str | list[str] | None, cls: str = "") -> str:
    """One or more paragraphs, or nothing."""
    texts = [text] if isinstance(text, str) else text or []
    return "\n".join(f"<p{f' class={chr(34)}{cls}{chr(34)}' if cls else ''}>{t}</p>" for t in texts if t)


def key(first: tuple[str, str], second: tuple[str, str]) -> str:
    return "<p class=\"key\">" + "".join(f"<span class=\"{cls}\">{text}</span>" for cls, text in (first, second)) + "</p>"
