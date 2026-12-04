"""Run: python -m bondval.demo  -> writes report.html (open it in a browser)."""
from html import escape

from .market import generate_market
from .model import ValuationModel

COLORS = {"OK": "#1a7f37", "LOW_CONFIDENCE": "#b35900", "REFUSED": "#c62828"}


def render(day: int = 110, shock_day=None, limit: int = 40) -> str:
    market = generate_market(shock_day=shock_day)
    model = ValuationModel(market)
    quotes = model.quote_many([b.bond_id for b in market.bonds], day)
    counts = {key: 0 for key in COLORS}
    for q in quotes.values():
        counts[q.status if q else "REFUSED"] += 1

    rows = []
    for bond in market.bonds[:limit]:
        q = quotes[bond.bond_id]
        true = market.true_price[(bond.bond_id, day)]
        status = q.status if q else "REFUSED"
        cells = [bond.bond_id, bond.rating, bond.sector, f"{bond.years:.1f}"]
        bar = ""
        if q:
            # Bar scale: 10 price units across 200 px, centred on the estimate.
            x = lambda p: max(0.0, min(200.0, 100 + (p - q.price) * 20))
            bar = (f'<svg width="200" height="14"><rect x="{x(q.low):.1f}" y="4" height="6" '
                   f'width="{x(q.high) - x(q.low):.1f}" fill="{COLORS[status]}" opacity=".35"/>'
                   f'<rect x="99" y="1" width="2" height="12" fill="{COLORS[status]}"/>'
                   f'<circle cx="{x(true):.1f}" cy="7" r="3" fill="#222"/></svg>')
            cells += [f"{q.price:.2f}", f"{q.low:.2f} - {q.high:.2f}"]
        else:
            cells += ["-", "-"]
        tds = "".join(f"<td>{escape(c)}</td>" for c in cells)
        rows.append(f'<tr>{tds}<td>{bar}</td><td>{true:.2f}</td>'
                    f'<td style="color:{COLORS[status]}"><b>{status}</b></td></tr>')

    summary = " | ".join(f"{k}: {v}" for k, v in counts.items())
    heads = ["Bond", "Rating", "Sector", "Years", "Estimate", "90% range", "Range (dot = truth)",
             "True (synthetic)", "Status"]
    return ('<!doctype html><meta charset="utf-8"><title>Bond valuation demo</title>'
            '<style>body{font-family:sans-serif;margin:24px}td,th{padding:4px 10px;'
            'border-bottom:1px solid #ddd;text-align:left}table{border-collapse:collapse}</style>'
            f'<h2>Illiquid bond valuation, day {day}</h2>'
            '<p>Synthetic data. True price is shown only to check the model; it is never an input.</p>'
            f'<p>All {len(quotes)} bonds: {summary}. First {limit} shown.</p>'
            f'<table><tr>{"".join(f"<th>{h}</th>" for h in heads)}</tr>{"".join(rows)}</table>')


def main() -> None:
    for name, shock in (("report.html", None), ("report_shock.html", 100)):
        with open(name, "w", encoding="utf-8") as f:
            f.write(render(shock_day=shock))
        print(f"wrote {name}")


if __name__ == "__main__":
    main()
