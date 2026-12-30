# Optional charts

Charts are for display only. Breakevens and max profit or loss come from `payoff_summary`, never from the plotted grid. Requires matplotlib (optional dependency); any other plotting library works the same way with the arrays below.

## Payoff diagram with volatility scenarios

```python
import sys
import numpy as np
import matplotlib.pyplot as plt

sys.path.insert(0, "scripts")  # path to this skill's scripts folder
from options import Leg, payoff_summary, expiry_pnl, scenario_grid

legs = [Leg("put", -1, 90, premium=1.5), Leg("put", 1, 85, premium=0.5),
        Leg("call", -1, 110, premium=1.5), Leg("call", 1, 115, premium=0.5)]
T, r, iv, spot = 30 / 365, 0.03, 0.20, 100.0
summary = payoff_summary(legs, T=T, r=r)

strikes = [leg.strike for leg in legs if leg.strike]
lo, hi = min(strikes + summary.breakevens) * 0.9, max(strikes + summary.breakevens) * 1.1
grid = np.linspace(lo, hi, 400)  # widened to include every breakeven
expiry = expiry_pnl(legs, grid, total_entry_cost=summary.entry_cost)
ivs = [iv * m for m in (0.5, 0.75, 1.0, 1.25, 1.5)]
theo = scenario_grid(legs, grid, ivs, horizon=0.0, total_entry_cost=summary.entry_cost, T=T, r=r)

fig, ax = plt.subplots(figsize=(10, 6))
ax.fill_between(grid, expiry, 0, where=expiry >= 0, alpha=0.15, color="green")
ax.fill_between(grid, expiry, 0, where=expiry < 0, alpha=0.15, color="red")
ax.plot(grid, expiry, lw=2, label="At expiry")
for sigma, row in zip(ivs, theo):
    ax.plot(grid, row, lw=1, ls="--", label=f"Today, IV {sigma:.0%}")
ax.axhline(0, color="black", lw=0.8)
ax.axvline(spot, color="gray", ls=":", label=f"Spot {spot:g}")
for k in strikes:
    ax.axvline(k, color="purple", ls="--", lw=0.6, alpha=0.5)
for b in summary.breakevens:
    ax.scatter([b], [0], color="red", zorder=5)
    ax.annotate(f"BE {b:.2f}", (b, 0), textcoords="offset points", xytext=(0, 12), ha="center")
fmt = lambda v, unb: "unlimited" if unb else f"{v:,.2f}"
ax.text(0.02, 0.97, f"Max profit: {fmt(summary.max_profit, summary.profit_unbounded)}\n"
                    f"Max loss: {fmt(summary.max_loss, summary.loss_unbounded)}",
        transform=ax.transAxes, va="top", bbox=dict(boxstyle="round", fc="white", alpha=0.8))
ax.set_xlabel("Underlying price"); ax.set_ylabel("P&L"); ax.grid(alpha=0.3); ax.legend()
fig.tight_layout(); fig.savefig("payoff.png", dpi=150)
```

## Greeks profile across spot

```python
from options import portfolio_greeks
names = ["delta", "gamma", "vega", "theta"]
prof = {n: [] for n in names}
for s in grid:
    g = portfolio_greeks(legs, float(s), T=T, r=r, iv=iv)
    for n in names:
        prof[n].append(g[n])
fig, axes = plt.subplots(len(names), 1, sharex=True, figsize=(9, 2.2 * len(names)))
for a, n in zip(axes, names):
    a.plot(grid, prof[n]); a.axhline(0, color="black", lw=0.5); a.axvline(spot, color="gray", ls=":")
    a.set_title(n.capitalize())
fig.tight_layout(); fig.savefig("greeks.png", dpi=150)
```

Interactive libraries work the same way: feed them `grid`, `expiry`, each row of `theo` and the summary numbers.
