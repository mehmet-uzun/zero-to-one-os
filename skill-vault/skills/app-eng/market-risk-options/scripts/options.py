#!/usr/bin/env python3
"""European option pricing, Greeks, implied volatility and multi-leg payoff analysis.

Conventions, fixed here so callers never have to guess:
  * ``T`` in years; ``r`` and ``q`` continuously compounded annual rates.
  * ``theta`` per calendar day; ``vega`` and ``rho`` per 1 percentage point;
    ``delta`` and ``gamma`` per 1.0 of spot. Nothing is rounded.
  * Leg quantity is signed (``qty > 0`` long, ``qty < 0`` short). Premium is a
    non-negative per-unit price. Entry cost = sum(qty * premium * multiplier),
    so a positive entry cost is a net debit and a negative one a net credit.
    Never put a sign on both the quantity and the premium.
  * Expiry breakevens and max profit/loss are solved from the piecewise-linear
    payoff (kinks only at S = 0 and at each strike, plus the right-tail slope),
    never read off a chart grid.

Degenerate inputs return a point-mass value instead of raising: at expiry (or
for non-positive spot/strike) the price is immediate intrinsic value; with time
left but ``sigma <= 0`` it is the discounted forward intrinsic value.

Requirements: Python 3.9+, numpy. No scipy needed (normal CDF via math.erfc,
root finding by bisection).

CLI (prints JSON):
  python3 options.py price  --S 100 --K 100 --T 0.25 --r 0.03 --sigma 0.2 --type call
  python3 options.py iv     --price 5 --S 100 --K 100 --T 0.25 --r 0.03 --type call
  python3 options.py payoff --legs legs.json [--multiplier 100] [--commission 0.001]
  python3 options.py grid   --legs legs.json --entry-spot 100 --T 0.25 --iv 0.2 --horizon 0.08
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

import numpy as np

__all__ = [
    "normalise_option_type",
    "bs_price",
    "bs_greeks",
    "implied_volatility",
    "parity_gap",
    "Leg",
    "legs_from_dicts",
    "PayoffSummary",
    "entry_cost",
    "expiry_pnl",
    "payoff_summary",
    "mark_value",
    "scenario_grid",
    "portfolio_greeks",
    "iv_rank",
    "iv_percentile",
    "gamma_scalp_pnl",
    "rehedge_due",
]

MAX_SIGMA = 10.0
"""Widest volatility the implied-vol search considers (1000%). Treat IV > 5.0 as a suspect print."""
MIN_SIGMA = 1e-6
MIN_VEGA = 1e-10
MAX_SEED_SIGMA = 5.0
MIN_SEED_SIGMA = 1e-3
SIGMA_RESOLUTION = 0.01
"""A solved vol is reported only if moving sigma by one vol point moves the price by more than ``tol``."""

_CALL, _PUT, _STOCK = "call", "put", "stock"
_CALL_ALIASES = frozenset({"call", "calls", "c"})
_PUT_ALIASES = frozenset({"put", "puts", "p"})
_STOCK_ALIASES = frozenset({"stock", "underlying", "spot", "s"})
_TOL = 1e-9


# --------------------------------------------------------------------------- normal helpers


def _ncdf(x: float) -> float:
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def _npdf(x: float) -> float:
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


def normalise_option_type(option_type: str) -> str:
    """Fold an option type to "call" or "put". Unknown strings raise; a typo is never defaulted."""
    folded = str(option_type).strip().lower()
    if folded in _CALL_ALIASES:
        return _CALL
    if folded in _PUT_ALIASES:
        return _PUT
    raise ValueError(
        f"unrecognised option_type {option_type!r}; accepted (any case): "
        f"{sorted(_CALL_ALIASES)} for a call, {sorted(_PUT_ALIASES)} for a put"
    )


def _intrinsic(S: float, K: float, option_type: str) -> float:
    return float(max(S - K, 0.0) if option_type == _CALL else max(K - S, 0.0))


# --------------------------------------------------------------------------- Black-Scholes-Merton


def bs_price(S: float, K: float, T: float, r: float, sigma: float,
             option_type: str = "call", q: float = 0.0) -> float:
    """European option price (Black-Scholes-Merton with continuous dividend yield ``q``)."""
    option_type = normalise_option_type(option_type)
    if T <= 0 or S <= 0 or K <= 0:
        return _intrinsic(S, K, option_type)
    spot_pv, strike_pv = S * math.exp(-q * T), K * math.exp(-r * T)
    if sigma <= 0:
        return float(max(spot_pv - strike_pv, 0.0) if option_type == _CALL else max(strike_pv - spot_pv, 0.0))
    sqrt_t = math.sqrt(T)
    d1 = (math.log(S / K) + (r - q + 0.5 * sigma**2) * T) / (sigma * sqrt_t)
    d2 = d1 - sigma * sqrt_t
    if option_type == _CALL:
        return float(spot_pv * _ncdf(d1) - strike_pv * _ncdf(d2))
    return float(strike_pv * _ncdf(-d2) - spot_pv * _ncdf(-d1))


def bs_greeks(S: float, K: float, T: float, r: float, sigma: float,
              option_type: str = "call", q: float = 0.0) -> dict[str, float]:
    """Delta, gamma, theta (per day), vega and rho (per 1 pp) for one long option.

    At expiry an in-the-money option keeps unit delta (+1 call, -1 put) and an
    at-the-money one gets +/-0.5, so call delta - put delta stays 1 everywhere.
    """
    option_type = normalise_option_type(option_type)
    if T <= 0 or S <= 0 or K <= 0:
        if S == K:
            delta = 0.5 if option_type == _CALL else -0.5
        elif option_type == _CALL:
            delta = 1.0 if S > K else 0.0
        else:
            delta = -1.0 if S < K else 0.0
        return {"delta": delta, "gamma": 0.0, "theta": 0.0, "vega": 0.0, "rho": 0.0}

    disc_q, disc_r = math.exp(-q * T), math.exp(-r * T)
    if sigma <= 0:
        spot_pv, strike_pv = S * disc_q, K * disc_r
        moneyness = spot_pv - strike_pv
        if moneyness == 0:
            w = 0.5
        elif option_type == _CALL:
            w = 1.0 if moneyness > 0 else 0.0
        else:
            w = 1.0 if moneyness < 0 else 0.0
        sign = 1.0 if option_type == _CALL else -1.0
        return {
            "delta": sign * w * disc_q,
            "gamma": 0.0,
            "theta": sign * w * (q * spot_pv - r * strike_pv) / 365.0,
            "vega": 0.0,
            "rho": sign * w * K * T * disc_r / 100.0,
        }

    sqrt_t = math.sqrt(T)
    d1 = (math.log(S / K) + (r - q + 0.5 * sigma**2) * T) / (sigma * sqrt_t)
    d2 = d1 - sigma * sqrt_t
    pdf = _npdf(d1)
    carry = -(S * disc_q * pdf * sigma) / (2.0 * sqrt_t)
    if option_type == _CALL:
        delta = disc_q * _ncdf(d1)
        theta = carry - r * K * disc_r * _ncdf(d2) + q * S * disc_q * _ncdf(d1)
        rho = K * T * disc_r * _ncdf(d2) / 100.0
    else:
        delta = disc_q * (_ncdf(d1) - 1.0)
        theta = carry + r * K * disc_r * _ncdf(-d2) - q * S * disc_q * _ncdf(-d1)
        rho = -K * T * disc_r * _ncdf(-d2) / 100.0
    return {
        "delta": float(delta),
        "gamma": float(disc_q * pdf / (S * sigma * sqrt_t)),
        "theta": float(theta / 365.0),
        "vega": float(S * disc_q * pdf * sqrt_t / 100.0),
        "rho": float(rho),
    }


def parity_gap(call: float, put: float, S: float, K: float, T: float, r: float, q: float = 0.0) -> float:
    """``call - put - (S e^{-qT} - K e^{-rT})``. Near zero for consistent European quotes."""
    return float(call - put - (S * math.exp(-q * T) - K * math.exp(-r * T)))


def _bisect(f, lo: float, hi: float, xtol: float, maxiter: int) -> float:
    flo, fhi = f(lo), f(hi)
    if flo == 0:
        return lo
    if fhi == 0:
        return hi
    if flo * fhi > 0:
        raise ValueError("bracket does not straddle a root")
    for _ in range(maxiter):
        mid = 0.5 * (lo + hi)
        fmid = f(mid)
        if fmid == 0 or (hi - lo) * 0.5 < xtol:
            return mid
        if flo * fmid < 0:
            hi = mid
        else:
            lo, flo = mid, fmid
    raise RuntimeError("bisection did not converge")


def implied_volatility(market_price: float, S: float, K: float, T: float, r: float,
                       option_type: str = "call", q: float = 0.0,
                       tol: float = 1e-6, max_iter: int = 200) -> float:
    """Invert Black-Scholes for volatility: Newton from a Brenner-Subrahmanyam seed, then bisection.

    Raises ValueError when the quote is outside the no-arbitrage interval
    (below the DISCOUNTED forward intrinsic, or at/above ``S e^{-qT}`` for a
    call and ``K e^{-rT}`` for a put). Returns nan when no volatility is found
    or when the quote does not identify one (price flat in sigma: very deep
    ITM/OTM or right before expiry). A confident wrong number is worse than nan.
    """
    option_type = normalise_option_type(option_type)
    if T <= 0:
        raise ValueError(f"T must be > 0 to imply a volatility, got {T}")
    if S <= 0 or K <= 0:
        raise ValueError(f"S and K must be > 0, got S={S}, K={K}")
    spot_pv, strike_pv = S * math.exp(-q * T), K * math.exp(-r * T)
    if option_type == _CALL:
        lower, upper = max(spot_pv - strike_pv, 0.0), spot_pv
    else:
        lower, upper = max(strike_pv - spot_pv, 0.0), strike_pv
    if market_price < lower - tol:
        raise ValueError(f"market price {market_price} is below intrinsic value {lower}")
    if market_price >= upper:
        raise ValueError(f"market price {market_price} is at or above the no-arbitrage ceiling {upper}")

    def identified(candidate: float) -> float:
        vega = bs_greeks(S, K, T, r, candidate, option_type, q)["vega"] * 100.0
        return candidate if abs(vega) * SIGMA_RESOLUTION >= tol else float("nan")

    sigma = math.sqrt(2.0 * math.pi / T) * market_price / S
    sigma = min(max(sigma, MIN_SEED_SIGMA), MAX_SEED_SIGMA)
    for _ in range(max_iter):
        diff = bs_price(S, K, T, r, sigma, option_type, q) - market_price
        if abs(diff) < tol:
            return identified(sigma)
        vega = bs_greeks(S, K, T, r, sigma, option_type, q)["vega"] * 100.0
        if abs(vega) < MIN_VEGA:
            break
        sigma = min(max(sigma - diff / vega, MIN_SIGMA), MAX_SIGMA)
    try:
        root = _bisect(lambda v: bs_price(S, K, T, r, v, option_type, q) - market_price,
                       MIN_SIGMA, MAX_SIGMA, xtol=1e-10, maxiter=400)
    except (ValueError, RuntimeError):
        return float("nan")
    if abs(bs_price(S, K, T, r, root, option_type, q) - market_price) >= tol:
        return float("nan")
    return identified(root)


# --------------------------------------------------------------------------- legs


@dataclass(frozen=True)
class Leg:
    """One position leg.

    kind: "call", "put" or "stock" (the underlying, for covered calls, collars...).
    qty: signed, non-zero; > 0 long, < 0 short. Same lot unit as ``multiplier``.
    strike: option strike (> 0); ignored for stock.
    premium: non-negative per-unit entry price; for stock the entry price.
        None = price the option with Black-Scholes at entry (stock: entry spot).
    expiry: years to expiry at entry (options); None = use the common ``T``.
    sigma: per-leg volatility for theoretical pricing; None = the common ``iv``.
    """

    kind: str
    qty: float
    strike: float | None = None
    premium: float | None = None
    expiry: float | None = None
    sigma: float | None = None

    def __post_init__(self) -> None:
        folded = str(self.kind).strip().lower()
        kind = _STOCK if folded in _STOCK_ALIASES else normalise_option_type(folded)
        object.__setattr__(self, "kind", kind)
        if isinstance(self.qty, bool) or not math.isfinite(float(self.qty)) or float(self.qty) == 0:
            raise ValueError("qty must be a finite non-zero number (sign = long/short)")
        if kind != _STOCK and (self.strike is None or not math.isfinite(self.strike) or self.strike <= 0):
            raise ValueError("option legs need a positive finite strike")
        if self.premium is not None and (not math.isfinite(self.premium) or self.premium < 0):
            raise ValueError("premium must be non-negative; the sign of qty carries long/short")
        if self.expiry is not None and self.expiry < 0:
            raise ValueError("expiry must be >= 0 years")

    @property
    def is_option(self) -> bool:
        return self.kind != _STOCK


def legs_from_dicts(items: Iterable[dict]) -> list[Leg]:
    """Build legs from dicts with keys type|kind, qty, strike, premium, expiry, sigma."""
    legs = []
    for i, d in enumerate(items):
        try:
            legs.append(Leg(
                kind=d.get("type", d.get("kind")),
                qty=float(d["qty"]),
                strike=None if d.get("strike") is None else float(d["strike"]),
                premium=None if d.get("premium") is None else float(d["premium"]),
                expiry=None if d.get("expiry") is None else float(d["expiry"]),
                sigma=None if d.get("sigma") is None else float(d["sigma"]),
            ))
        except (KeyError, ValueError, TypeError) as exc:
            raise ValueError(f"legs[{i}]: {exc}") from exc
    if not legs:
        raise ValueError("at least one leg is required")
    return legs


def _leg_T(leg: Leg, T: float | None) -> float:
    t = leg.expiry if leg.expiry is not None else T
    if t is None:
        raise ValueError("time to expiry needed: pass T or set leg.expiry")
    return float(t)


def _leg_premium(leg: Leg, entry_spot, T, r, iv, q) -> float:
    if leg.premium is not None:
        return float(leg.premium)
    if leg.kind == _STOCK:
        if entry_spot is None:
            raise ValueError("stock leg without premium needs entry_spot")
        return float(entry_spot)
    sigma = leg.sigma if leg.sigma is not None else iv
    if entry_spot is None or sigma is None:
        raise ValueError("option leg without premium needs entry_spot and iv (or leg.sigma) to price it")
    return bs_price(entry_spot, leg.strike, _leg_T(leg, T), r, sigma, leg.kind, q)


def entry_cost(legs: Sequence[Leg], *, entry_spot: float | None = None, T: float | None = None,
               r: float = 0.0, iv: float | None = None, q: float = 0.0,
               multiplier: float = 1.0, commission_rate: float = 0.0) -> dict[str, float]:
    """Signed entry cost: ``net_premium`` (> 0 debit), ``commission`` (>= 0), ``total``."""
    if multiplier <= 0:
        raise ValueError("multiplier must be positive")
    if not 0.0 <= commission_rate < 1.0:
        raise ValueError("commission_rate must be in [0, 1)")
    premiums = [_leg_premium(leg, entry_spot, T, r, iv, q) for leg in legs]
    net = float(sum(leg.qty * p * multiplier for leg, p in zip(legs, premiums)))
    fee = float(sum(abs(leg.qty) * p * multiplier * commission_rate for leg, p in zip(legs, premiums)))
    return {"net_premium": net, "commission": fee, "total": net + fee, "premiums": premiums}


def _value_at_expiry(legs: Sequence[Leg], spots: np.ndarray) -> np.ndarray:
    total = np.zeros_like(spots, dtype=float)
    for leg in legs:
        if leg.kind == _CALL:
            total += leg.qty * np.maximum(spots - leg.strike, 0.0)
        elif leg.kind == _PUT:
            total += leg.qty * np.maximum(leg.strike - spots, 0.0)
        else:
            total += leg.qty * spots
    return total


def expiry_pnl(legs: Sequence[Leg], spots, *, total_entry_cost: float, multiplier: float = 1.0) -> np.ndarray:
    """Expiry P&L at each spot: value at expiry * multiplier - total entry cost."""
    s = np.asarray(spots, dtype=float)
    if (s < 0).any():
        raise ValueError("spots must be non-negative")
    return _value_at_expiry(legs, s) * multiplier - total_entry_cost


@dataclass
class PayoffSummary:
    net_premium: float
    commission: float
    entry_cost: float
    breakevens: list[float]
    zero_intervals: list[tuple[float, float | None]]
    max_profit: float
    max_loss: float
    profit_unbounded: bool
    loss_unbounded: bool
    right_slope: float
    critical_points: list[tuple[float, float]] = field(default_factory=list)

    def as_dict(self) -> dict:
        def fin(x):
            return None if math.isinf(x) else x
        return {
            "net_premium": self.net_premium,
            "debit_or_credit": "debit" if self.net_premium > 0 else "credit" if self.net_premium < 0 else "zero",
            "commission": self.commission,
            "entry_cost": self.entry_cost,
            "breakevens": self.breakevens,
            "zero_intervals": [list(z) for z in self.zero_intervals],
            "max_profit": fin(self.max_profit),
            "profit_unbounded": self.profit_unbounded,
            "max_loss": fin(self.max_loss),
            "loss_unbounded": self.loss_unbounded,
            "right_slope": self.right_slope,
            "critical_points": [list(p) for p in self.critical_points],
        }


def payoff_summary(legs: Sequence[Leg], *, entry_spot: float | None = None, T: float | None = None,
                   r: float = 0.0, iv: float | None = None, q: float = 0.0,
                   multiplier: float = 1.0, commission_rate: float = 0.0) -> PayoffSummary:
    """Analytic expiry summary: breakevens, zero-P&L intervals, max profit and max loss.

    All option legs must share one expiry (for calendars and diagonals use
    ``scenario_grid`` at the near expiry). Max loss is reported as a signed P&L
    (negative = loss) or -inf when unbounded.
    """
    legs = list(legs)
    if not legs:
        raise ValueError("at least one leg is required")
    # A leg without its own expiry uses the common T, so compare effective expiries.
    expiries = {leg.expiry if leg.expiry is not None else T for leg in legs if leg.is_option}
    expiries.discard(None)
    if len(expiries) > 1:
        raise ValueError("legs have different expiries; use scenario_grid at the near expiry instead")
    cost = entry_cost(legs, entry_spot=entry_spot, T=T, r=r, iv=iv, q=q,
                      multiplier=multiplier, commission_rate=commission_rate)
    crit = np.asarray(sorted({0.0, *(float(l.strike) for l in legs if l.is_option)}), dtype=float)
    vals = expiry_pnl(legs, crit, total_entry_cost=cost["total"], multiplier=multiplier)
    right_slope = float(sum(l.qty for l in legs if l.kind in (_CALL, _STOCK)) * multiplier)
    tol = _TOL * max(1.0, float(np.max(np.abs(vals))), abs(right_slope))

    roots: list[float] = []
    intervals: list[tuple[float, float | None]] = []
    for i in range(crit.size - 1):
        a, b, fa, fb = float(crit[i]), float(crit[i + 1]), float(vals[i]), float(vals[i + 1])
        if abs(fa) <= tol and abs(fb) <= tol:
            intervals.append((a, b))
        elif fa * fb < 0 and abs(fa) > tol and abs(fb) > tol:
            roots.append(a + fa / (fa - fb) * (b - a))
    last_s, last_v = float(crit[-1]), float(vals[-1])
    if abs(right_slope) <= tol and abs(last_v) <= tol:
        intervals.append((last_s, None))
    elif abs(right_slope) > tol:
        tail_root = last_s - last_v / right_slope
        if tail_root > last_s + tol:
            roots.append(tail_root)
    merged: list[tuple[float, float | None]] = []
    for start, end in intervals:
        if merged and merged[-1][1] is not None and abs(merged[-1][1] - start) <= tol:
            merged[-1] = (merged[-1][0], end)
        else:
            merged.append((start, end))

    def in_interval(s: float) -> bool:
        return any(s >= a - tol and (b is None or s <= b + tol) for a, b in merged)

    for s, v in zip(crit, vals):
        if abs(float(v)) <= tol and not in_interval(float(s)):
            roots.append(float(s))
    roots.sort()
    dedup: list[float] = []
    for x in roots:
        if not dedup or abs(x - dedup[-1]) > tol:
            dedup.append(x)

    profit_unbounded = right_slope > tol
    loss_unbounded = right_slope < -tol
    return PayoffSummary(
        net_premium=cost["net_premium"],
        commission=cost["commission"],
        entry_cost=cost["total"],
        breakevens=dedup,
        zero_intervals=merged,
        max_profit=math.inf if profit_unbounded else float(np.max(vals)),
        max_loss=-math.inf if loss_unbounded else float(np.min(vals)),
        profit_unbounded=profit_unbounded,
        loss_unbounded=loss_unbounded,
        right_slope=right_slope,
        critical_points=[(float(s), float(v)) for s, v in zip(crit, vals)],
    )


# --------------------------------------------------------------------------- marks, scenarios, Greeks


def mark_value(legs: Sequence[Leg], spot: float, *, horizon: float = 0.0, T: float | None = None,
               r: float = 0.0, iv: float | None = None, q: float = 0.0, multiplier: float = 1.0) -> float:
    """Theoretical position value after ``horizon`` years at ``spot`` (no entry cost deducted).

    Each option leg is repriced with T_remaining = expiry - horizon; a leg past
    its expiry is valued at intrinsic. ``iv`` overrides every leg's own sigma
    when given; otherwise leg.sigma is used.
    """
    total = 0.0
    for leg in legs:
        if leg.kind == _STOCK:
            total += leg.qty * spot
            continue
        sigma = iv if iv is not None else leg.sigma
        if sigma is None:
            raise ValueError("pass iv or set leg.sigma to mark option legs")
        t_left = max(_leg_T(leg, T) - horizon, 0.0)
        total += leg.qty * bs_price(spot, leg.strike, t_left, r, sigma, leg.kind, q)
    return float(total * multiplier)


def scenario_grid(legs: Sequence[Leg], spots, ivs, *, horizon: float, total_entry_cost: float,
                  T: float | None = None, r: float = 0.0, q: float = 0.0, multiplier: float = 1.0) -> np.ndarray:
    """Mark-to-model P&L matrix shaped (len(ivs), len(spots)) after ``horizon`` years.

    Typical IV scenarios: current IV x [0.5, 0.75, 1.0, 1.25, 1.5]. At
    ``horizon`` equal to the common expiry the grid equals ``expiry_pnl``.
    """
    s = np.asarray(spots, dtype=float)
    v = np.asarray(ivs, dtype=float)
    if (v <= 0).any() or (s < 0).any():
        raise ValueError("ivs must be positive and spots non-negative")
    grid = np.empty((v.size, s.size))
    for i, sigma in enumerate(v):
        for j, spot in enumerate(s):
            grid[i, j] = mark_value(legs, float(spot), horizon=horizon, T=T, r=r, iv=float(sigma),
                                    q=q, multiplier=multiplier) - total_entry_cost
    return grid


def portfolio_greeks(legs: Sequence[Leg], spot: float, *, T: float | None = None, r: float = 0.0,
                     iv: float | None = None, q: float = 0.0, multiplier: float = 1.0) -> dict[str, float]:
    """Position Greeks: sum of qty * multiplier * per-option Greek; stock adds qty * multiplier delta."""
    out = {"delta": 0.0, "gamma": 0.0, "theta": 0.0, "vega": 0.0, "rho": 0.0}
    for leg in legs:
        if leg.kind == _STOCK:
            out["delta"] += leg.qty * multiplier
            continue
        sigma = leg.sigma if leg.sigma is not None else iv
        if sigma is None:
            raise ValueError("pass iv or set leg.sigma")
        g = bs_greeks(spot, leg.strike, _leg_T(leg, T), r, sigma, leg.kind, q)
        for k in out:
            out[k] += leg.qty * multiplier * g[k]
    return out


def iv_rank(current_iv: float, low_52w: float, high_52w: float) -> float:
    """IV rank in [0, 100]: (current - low) / (high - low) * 100."""
    if high_52w <= low_52w:
        raise ValueError("high must exceed low")
    return float((current_iv - low_52w) / (high_52w - low_52w) * 100.0)


def iv_percentile(current_iv: float, history: Sequence[float]) -> float:
    """Share of the IV history (e.g. last 252 days) strictly below the current IV, in percent."""
    h = np.asarray(history, dtype=float)
    h = h[np.isfinite(h)]
    if h.size == 0:
        raise ValueError("empty IV history")
    return float(np.mean(h < current_iv) * 100.0)


def gamma_scalp_pnl(gamma: float, spot: float, realized_vol: float, implied_vol: float, T: float) -> float:
    """Approximate P&L of a delta-hedged option position: 0.5 * gamma * S^2 * (RV^2 - IV^2) * T.

    Positive for long gamma when realised volatility beats implied. Ignores
    transaction costs, discrete hedging error and the path of gamma.
    """
    return float(0.5 * gamma * spot**2 * (realized_vol**2 - implied_vol**2) * T)


def rehedge_due(gamma: float, spot: float, sigma: float, dt_years: float, cost_per_rebalance: float) -> bool:
    """Heuristic delta-rehedge trigger: |gamma| * S^2 * sigma^2 * dt > 2 * cost of one rebalance.

    The left side is twice the expected gamma P&L over the interval; hedge when it
    outweighs a round trip of costs. A rule of thumb, not an optimal hedging band.
    """
    return bool(abs(gamma) * spot**2 * sigma**2 * dt_years > 2.0 * cost_per_rebalance)


# --------------------------------------------------------------------------- CLI


def _load_legs(path: str) -> list[Leg]:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return legs_from_dicts(data["legs"] if isinstance(data, dict) else data)


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Option pricing, Greeks, IV and payoff analysis.")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp, need_sigma=True):
        sp.add_argument("--S", type=float, required=True)
        sp.add_argument("--K", type=float, required=True)
        sp.add_argument("--T", type=float, required=True, help="years")
        sp.add_argument("--r", type=float, default=0.0)
        sp.add_argument("--q", type=float, default=0.0)
        sp.add_argument("--type", default="call")
        if need_sigma:
            sp.add_argument("--sigma", type=float, required=True)

    common(sub.add_parser("price", help="price and Greeks of one option"))
    iv = sub.add_parser("iv", help="implied volatility from a market price")
    common(iv, need_sigma=False)
    iv.add_argument("--price", type=float, required=True)

    for name in ("payoff", "grid"):
        sp = sub.add_parser(name)
        sp.add_argument("--legs", required=True, help='JSON file: [{"type": "call", "strike": 100, "qty": 1, "premium": 5}, ...]')
        sp.add_argument("--entry-spot", type=float, default=None)
        sp.add_argument("--T", type=float, default=None, help="years to expiry at entry")
        sp.add_argument("--r", type=float, default=0.0)
        sp.add_argument("--q", type=float, default=0.0)
        sp.add_argument("--iv", type=float, default=None)
        sp.add_argument("--multiplier", type=float, default=1.0)
        sp.add_argument("--commission", type=float, default=0.0)
        if name == "grid":
            sp.add_argument("--horizon", type=float, required=True, help="years elapsed")
            sp.add_argument("--spots", type=float, nargs="+", default=None)
            sp.add_argument("--iv-mult", type=float, nargs="+", default=[0.5, 0.75, 1.0, 1.25, 1.5])

    a = p.parse_args(argv)
    if a.cmd == "price":
        res = {"price": bs_price(a.S, a.K, a.T, a.r, a.sigma, a.type, a.q),
               **bs_greeks(a.S, a.K, a.T, a.r, a.sigma, a.type, a.q),
               "units": "theta per calendar day; vega and rho per 1 percentage point"}
    elif a.cmd == "iv":
        val = implied_volatility(a.price, a.S, a.K, a.T, a.r, a.type, a.q)
        res = {"implied_volatility": None if math.isnan(val) else val,
               "identified": not math.isnan(val)}
    else:
        legs = _load_legs(a.legs)
        kw = dict(entry_spot=a.entry_spot, T=a.T, r=a.r, iv=a.iv, q=a.q, multiplier=a.multiplier)
        if a.cmd == "payoff":
            res = payoff_summary(legs, commission_rate=a.commission, **kw).as_dict()
        else:
            if a.iv is None or a.entry_spot is None:
                raise SystemExit("grid needs --iv and --entry-spot")
            # entry_cost, not payoff_summary: the grid must also work for calendars and diagonals.
            cost = entry_cost(legs, commission_rate=a.commission, **kw)["total"]
            spots = a.spots or list(np.linspace(0.7 * a.entry_spot, 1.3 * a.entry_spot, 13))
            ivs = [a.iv * m for m in a.iv_mult]
            g = scenario_grid(legs, spots, ivs, horizon=a.horizon, total_entry_cost=cost,
                              T=a.T, r=a.r, q=a.q, multiplier=a.multiplier)
            res = {"spots": [float(s) for s in spots], "ivs": ivs, "pnl": g.round(6).tolist(),
                   "entry_cost": cost}
    json.dump(res, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
