#!/usr/bin/env python3
"""Market risk measures: VaR/CVaR, drawdown, seeded Monte Carlo, EVT tail fit, stress tests.

SIGN CONVENTION (read before using anything here)
--------------------------------------------------
A loss is a positive number. Every risk magnitude returned by this module grows
as the risk gets worse:

* ``historical_var`` / ``parametric_var``: 0.028 means "a 2.8% loss".
* ``historical_cvar`` / ``parametric_cvar``: 0.042 means "a 4.2% average tail loss".
* ``max_drawdown_analysis()["max_drawdown"]``: 0.325 means "32.5% below the peak".
* ``analyze_mc_results()["var"|"cvar"]`` and ``stress_test()[...]["loss"]``: same.

Quantities that are returns rather than losses keep their natural sign and are
named ``*_return`` (``mean_return``, ``worst_5pct_return``), so a bad outcome
there is negative. Flip the sign once, at the presentation layer, never inside
a calculation.

``cvar >= var`` holds by construction for measures computed from the same sample
at the same confidence. It is NOT ``cvar >= var >= 0``: magnitudes are never
clipped, so a tail without an actual loss reports a negative loss (a gain).
Assert the ordering, never non-negativity.

Quantile convention: ``historical_var`` takes the non-interpolating lower order
statistic, element ``ceil((1 - confidence) * n) - 1`` of the ascending-sorted
returns, negated. ``historical_cvar`` averages that element and everything worse.

Requirements: Python 3.9+, numpy. pandas is optional (dated drawdown fields and
Series input). No scipy needed: the normal distribution comes from the standard
library and the GPD is fitted by profile likelihood.

CLI (prints JSON):
  python3 risk.py report prices.csv --column close --kind price
  python3 risk.py mc --s0 100 --mu 0.08 --sigma 0.2 --steps 252 --paths 10000 --seed 42
  python3 risk.py stress --exposures exposures.json [--scenarios scenarios.json]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections.abc import Mapping, Sequence
from statistics import NormalDist

import numpy as np

try:  # optional
    import pandas as pd
except ImportError:  # pragma: no cover - exercised only without pandas
    pd = None

__all__ = [
    "TRADING_DAYS_PER_YEAR",
    "HYPOTHETICAL_SCENARIOS",
    "simple_returns",
    "log_returns",
    "describe_returns",
    "rolling_volatility",
    "historical_var",
    "parametric_var",
    "historical_cvar",
    "parametric_cvar",
    "drawdown_series",
    "max_drawdown_analysis",
    "monte_carlo_gbm",
    "analyze_mc_results",
    "fit_gpd_tail",
    "hill_tail_index",
    "stress_test",
    "var_backtest",
    "kupiec_pof",
]

TRADING_DAYS_PER_YEAR = 252
"""Day count used to annualise volatility and to size a simulation step."""

GPD_SHAPE_SIGNIFICANCE_SIGMAS = 2.0
"""Standard errors a GPD shape must clear before the tail is called fat or bounded.

At 2.0 a truly exponential tail (1,500 exceedances) is labelled "exponential"
in about 97% of 200 refits while clearly fat (xi = +0.4) and clearly bounded
(xi = -0.35) tails are still caught every time. A 1.0 band would mislabel the
exponential case roughly a third of the time.
"""

_STD_NORMAL = NormalDist()

HYPOTHETICAL_SCENARIOS: dict[str, dict[str, float]] = {
    # Illustrative shocks as fractional price moves. Calibrate to your own book.
    "rate_shock_up_100bp": {
        "equity": -0.10, "bond_10y": -0.08, "bond_2y": -0.02, "gold": 0.05, "crypto": -0.15,
    },
    "credit_crisis": {
        "equity": -0.25, "bond_10y": 0.05, "credit_bond": -0.15, "gold": 0.10, "crypto": -0.30,
    },
    "liquidity_dry_up": {
        "equity": -0.20, "bond_10y": -0.05, "gold": -0.05, "crypto": -0.40, "cash": 0.0,
    },
    "geopolitical_conflict": {
        "equity": -0.15, "bond_10y": 0.03, "gold": 0.15, "oil": 0.30, "crypto": -0.20,
    },
}


# --------------------------------------------------------------------------- helpers


def _clean_returns(returns) -> np.ndarray:
    """Coerce a return series to a finite 1-D float array (NaN/inf dropped)."""
    values = np.asarray(returns, dtype=float)
    if values.ndim > 1:
        raise ValueError(f"returns must be 1-D, got shape {values.shape}")
    values = values.ravel()
    finite = values[np.isfinite(values)]
    if finite.size == 0:
        raise ValueError("returns contains no finite observation")
    return finite


def _validate_confidence(confidence: float) -> None:
    if not 0.0 < confidence < 1.0:
        raise ValueError(f"confidence must be in (0, 1), got {confidence}")


def _validate_horizon(horizon: int) -> None:
    if horizon < 1:
        raise ValueError(f"horizon must be >= 1, got {horizon}")


def _tail_index(n: int, confidence: float) -> int:
    """Index of the VaR order statistic: ceil((1 - c) * n) - 1, clamped to [0, n-1].

    (1 - c) * n carries float noise: (1 - 0.95) * 100 evaluates to
    5.000000000000004, and a bare ceil() then picks the 6th-worst return instead
    of the 5th, understating the loss. The product is rounded to 9 decimals first.
    """
    k = math.ceil(round((1.0 - confidence) * n, 9)) - 1
    return int(min(max(k, 0), n - 1))


def _norm_ppf(p: float) -> float:
    return float(_STD_NORMAL.inv_cdf(p))


def _norm_pdf(x: float) -> float:
    return float(math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi))


# --------------------------------------------------------------------------- returns


def simple_returns(prices) -> np.ndarray:
    """Period-over-period simple returns ``p[t] / p[t-1] - 1`` of a positive price series."""
    p = _clean_returns(prices)
    if p.size < 2:
        raise ValueError("need at least 2 prices")
    if (p <= 0).any():
        raise ValueError("prices must be strictly positive")
    return p[1:] / p[:-1] - 1.0


def log_returns(prices) -> np.ndarray:
    """Log returns ``ln(p[t] / p[t-1])`` of a positive price series."""
    return np.log1p(simple_returns(prices))


def describe_returns(returns, periods_per_year: int = TRADING_DAYS_PER_YEAR) -> dict:
    """Descriptive statistics of a return series.

    ``excess_kurtosis`` is kurtosis minus 3, so a normal sample reads about 0.
    Many libraries (pandas ``.kurt()`` included) report excess kurtosis; a
    threshold of "> 3 means fat tails" applies to raw ``kurtosis`` only.
    ``tail_ratio`` is |5th percentile| / 95th percentile; above 1 means the
    downside tail is wider than the upside tail.
    """
    x = _clean_returns(returns)
    n = x.size
    if n < 4:
        raise ValueError("describe_returns needs at least 4 observations")
    mean = float(x.mean())
    std = float(x.std(ddof=1))
    centred = x - mean
    m2 = float(np.mean(centred**2))
    m3 = float(np.mean(centred**3))
    m4 = float(np.mean(centred**4))
    skew = m3 / m2**1.5 if m2 > 0 else 0.0
    kurt = m4 / m2**2 if m2 > 0 else 0.0
    p5, p95 = float(np.percentile(x, 5.0)), float(np.percentile(x, 95.0))
    return {
        "n": int(n),
        "mean_return": mean,
        "volatility": std,
        "annualised_volatility": std * math.sqrt(periods_per_year),
        "skewness": float(skew),
        "kurtosis": float(kurt),
        "excess_kurtosis": float(kurt - 3.0),
        "worst_return": float(x.min()),
        "best_return": float(x.max()),
        "tail_ratio": abs(p5) / p95 if p95 > 0 else float("nan"),
    }


def rolling_volatility(returns, window: int = 30, periods_per_year: int = TRADING_DAYS_PER_YEAR) -> np.ndarray:
    """Annualised rolling volatility (ddof=1); the first ``window - 1`` entries are NaN.

    Use it as the historical-volatility input when synthesising option prices
    without a real option chain (label such results as synthetic).
    """
    x = np.asarray(returns, dtype=float).ravel()
    if window < 2:
        raise ValueError("window must be >= 2")
    out = np.full(x.size, np.nan)
    for end in range(window, x.size + 1):
        chunk = x[end - window:end]
        if np.isfinite(chunk).all():
            out[end - 1] = float(chunk.std(ddof=1)) * math.sqrt(periods_per_year)
    return out


# --------------------------------------------------------------------------- VaR / CVaR


def historical_var(returns, confidence: float = 0.95, horizon: int = 1) -> float:
    """Historical-simulation VaR as a positive loss magnitude.

    ``horizon`` scales by square-root-of-time, valid only for i.i.d. returns.
    A tail with no loss yields a negative value (a gain); it is not clipped.
    """
    _validate_confidence(confidence)
    _validate_horizon(horizon)
    values = np.sort(_clean_returns(returns))
    return float(-values[_tail_index(values.size, confidence)] * math.sqrt(horizon))


def parametric_var(returns, confidence: float = 0.95, horizon: int = 1) -> float:
    """Normal (variance-covariance) VaR: ``-(mu + z * sigma) * sqrt(horizon)``, z = ppf(1 - c).

    Do not assume this is the smaller figure. A fat tail inflates sigma, so at
    90-95% it usually reads ABOVE historical VaR; the classic understatement
    shows up only at 99% and deeper.
    """
    _validate_confidence(confidence)
    _validate_horizon(horizon)
    values = _clean_returns(returns)
    if values.size < 2:
        raise ValueError("parametric_var needs at least 2 observations")
    mu, sigma = float(values.mean()), float(values.std(ddof=1))
    z = _norm_ppf(1.0 - confidence)
    return float(-(mu + z * sigma) * math.sqrt(horizon))


def historical_cvar(returns, confidence: float = 0.95, horizon: int = 1) -> float:
    """Historical expected shortfall: mean of the VaR order statistic and everything worse."""
    _validate_confidence(confidence)
    _validate_horizon(horizon)
    values = np.sort(_clean_returns(returns))
    tail = values[: _tail_index(values.size, confidence) + 1]
    return float(-tail.mean() * math.sqrt(horizon))


def parametric_cvar(returns, confidence: float = 0.95, horizon: int = 1) -> float:
    """Normal expected shortfall: ``(-mu + sigma * pdf(z) / (1 - c)) * sqrt(horizon)``."""
    _validate_confidence(confidence)
    _validate_horizon(horizon)
    values = _clean_returns(returns)
    if values.size < 2:
        raise ValueError("parametric_cvar needs at least 2 observations")
    mu, sigma = float(values.mean()), float(values.std(ddof=1))
    z = _norm_ppf(1.0 - confidence)
    return float((-mu + sigma * _norm_pdf(z) / (1.0 - confidence)) * math.sqrt(horizon))


# --------------------------------------------------------------------------- drawdown


def _equity_values_and_index(equity):
    index = None
    if pd is not None and isinstance(equity, pd.Series):
        series = equity.astype(float)
        series = series[np.isfinite(series.to_numpy())]
        values, index = series.to_numpy(), series.index
    else:
        values = np.asarray(equity, dtype=float)
        if values.ndim > 1:
            raise ValueError(f"equity must be 1-D, got shape {values.shape}")
        values = values[np.isfinite(values)]
    if values.size == 0:
        raise ValueError("equity contains no finite observation")
    if (values <= 0.0).any():
        raise ValueError("equity must be strictly positive; rebase a PnL series to a positive net value first")
    return values, index


def drawdown_series(equity) -> np.ndarray:
    """Drawdown from the running peak as a positive fraction (0.25 = 25% below peak)."""
    values, _ = _equity_values_and_index(equity)
    return -(values / np.maximum.accumulate(values) - 1.0)


def max_drawdown_analysis(equity) -> dict:
    """Worst peak-to-trough decline and its recovery.

    Returns ``max_drawdown`` (positive fraction), ``peak``/``trough``/``recovery``
    (positions, or index labels for a pandas Series), ``recovered``,
    ``peak_to_trough_periods``, ``trough_to_recovery_periods``, and, for a
    pandas DatetimeIndex only, ``underwater_days`` and ``recovery_days``.
    Recovery means regaining the peak value, not bouncing off the trough.
    """
    values, index = _equity_values_and_index(equity)
    running_peak = np.maximum.accumulate(values)
    drawdown = values / running_peak - 1.0
    trough = int(np.argmin(drawdown))
    peak = int(np.argmax(values[: trough + 1]))
    back = np.flatnonzero(values[trough:] >= values[peak])
    recovery = int(trough + back[0]) if back.size else None

    def label(pos):
        if pos is None:
            return None
        return index[pos] if index is not None else pos

    dated = pd is not None and index is not None and isinstance(index, pd.DatetimeIndex)
    return {
        "max_drawdown": float(-drawdown[trough]),
        "peak": label(peak),
        "trough": label(trough),
        "recovery": label(recovery),
        "recovered": recovery is not None,
        "peak_to_trough_periods": trough - peak,
        "trough_to_recovery_periods": None if recovery is None else recovery - trough,
        "underwater_days": int((index[trough] - index[peak]).days) if dated else None,
        "recovery_days": int((index[recovery] - index[trough]).days) if dated and recovery is not None else None,
    }


# --------------------------------------------------------------------------- Monte Carlo


def monte_carlo_gbm(
    s0: float,
    mu: float,
    sigma: float,
    n_steps: int = TRADING_DAYS_PER_YEAR,
    n_paths: int = 10_000,
    *,
    seed: int,
    steps_per_year: int = TRADING_DAYS_PER_YEAR,
) -> np.ndarray:
    """Geometric Brownian motion paths, shape ``(n_paths, n_steps + 1)``; column 0 is ``s0``.

    ``mu`` and ``sigma`` are annualised. ``seed`` is keyword-only and required:
    an unseeded run cannot be regenerated, so the numbers in a report built on it
    cannot be checked. Terminal mean is ``s0 * exp(mu * T)``; the median is lower,
    ``s0 * exp((mu - sigma**2 / 2) * T)`` (volatility drag, not a bug).
    """
    if seed is None:
        raise ValueError("seed is required; pass an int and quote it in the report")
    if s0 <= 0.0:
        raise ValueError(f"s0 must be > 0, got {s0}")
    if sigma < 0.0:
        raise ValueError(f"sigma must be >= 0, got {sigma}")
    if n_steps < 1 or n_paths < 1 or steps_per_year < 1:
        raise ValueError("n_steps, n_paths and steps_per_year must be >= 1")
    dt = 1.0 / steps_per_year
    rng = np.random.default_rng(seed)
    shocks = rng.standard_normal((n_paths, n_steps))
    log_steps = (mu - 0.5 * sigma**2) * dt + sigma * math.sqrt(dt) * shocks
    paths = np.empty((n_paths, n_steps + 1), dtype=float)
    paths[:, 0] = s0
    paths[:, 1:] = s0 * np.exp(np.cumsum(log_steps, axis=1))
    return paths


def analyze_mc_results(paths, confidence: float = 0.95) -> dict:
    """Terminal-return summary of a simulated price matrix (column 0 = start).

    ``var``/``cvar`` use the same order-statistic convention as the historical
    functions, so simulated and historical figures are directly comparable.
    """
    _validate_confidence(confidence)
    matrix = np.asarray(paths, dtype=float)
    if matrix.ndim != 2 or matrix.shape[1] < 2:
        raise ValueError(f"paths must be 2-D with >= 2 columns, got shape {matrix.shape}")
    start = matrix[:, 0]
    if (start <= 0.0).any():
        raise ValueError("starting prices must be strictly positive")
    rets = matrix[:, -1] / start - 1.0
    return {
        "n_paths": int(rets.size),
        "mean_return": float(rets.mean()),
        "median_return": float(np.median(rets)),
        "std_return": float(rets.std(ddof=1)) if rets.size > 1 else 0.0,
        "var": historical_var(rets, confidence),
        "cvar": historical_cvar(rets, confidence),
        "prob_loss": float(np.mean(rets < 0.0)),
        "worst_5pct_return": float(np.percentile(rets, 5.0)),
        "best_5pct_return": float(np.percentile(rets, 95.0)),
    }


# --------------------------------------------------------------------------- tail (EVT)


def _gpd_fit_zero_location(x: np.ndarray) -> tuple[float, float]:
    """Maximum-likelihood GPD (shape, scale) with location fixed at 0.

    Profile likelihood in theta = xi / sigma: for a given theta the MLE shape is
    ``mean(log1p(theta * x))`` and the scale is ``xi / theta``, which turns the
    fit into a one-dimensional search. The search is restricted to xi >= -1,
    where the likelihood is bounded.
    """
    n = x.size
    xmax, xbar = float(x.max()), float(x.mean())
    if xmax <= 0 or xbar <= 0:
        raise ValueError("exceedances must contain positive values")

    def nll(theta: float) -> tuple[float, float, float]:
        if abs(theta) < 1e-14 / xbar:
            return n * (math.log(xbar) + 1.0), 0.0, xbar
        if theta * xmax <= -1.0:
            return math.inf, math.nan, math.nan
        xi = float(np.mean(np.log1p(theta * x)))
        if xi < -1.0 or xi == 0.0:
            return math.inf, math.nan, math.nan
        sigma = xi / theta
        if not sigma > 0:
            return math.inf, math.nan, math.nan
        return n * (math.log(sigma) + xi + 1.0), xi, sigma

    neg = -(1.0 / xmax) * np.concatenate([
        np.linspace(1e-6, 1.0 - 1e-6, 400), 1.0 - np.logspace(-10, -2, 120), np.logspace(-10, -2, 60),
    ])
    pos = np.logspace(-8, 6, 700) / xbar
    grid = np.unique(np.concatenate([neg, [0.0], pos]))
    values = np.array([nll(t)[0] for t in grid])
    best = int(np.argmin(values))
    lo = grid[max(best - 1, 0)]
    hi = grid[min(best + 1, grid.size - 1)]

    # golden-section refinement inside the bracketing grid cells
    g = (math.sqrt(5.0) - 1.0) / 2.0
    a, b = float(lo), float(hi)
    c, d = b - g * (b - a), a + g * (b - a)
    fc, fd = nll(c)[0], nll(d)[0]
    for _ in range(200):
        if abs(b - a) <= 1e-12 * max(1.0, abs(a), abs(b)) / xbar:
            break
        if fc <= fd:
            b, d, fd = d, c, fc
            c = b - g * (b - a)
            fc = nll(c)[0]
        else:
            a, c, fc = c, d, fd
            d = a + g * (b - a)
            fd = nll(d)[0]
    candidates = [float(grid[best]), c, d]
    theta = min(candidates, key=lambda t: nll(t)[0])
    _, xi, sigma = nll(theta)
    return float(xi), float(sigma)


def fit_gpd_tail(returns, threshold_pct: float = 5.0) -> dict:
    """Peaks-over-threshold fit of the loss tail with a generalised Pareto distribution.

    Exceedances are ``threshold - return`` for returns below the
    ``threshold_pct`` percentile, so they are non-negative and the GPD location
    is pinned at 0 (a floating location absorbs tail mass and biases the shape).

    ``tail_type`` is judged against ``shape_stderr`` = |1 + xi| / sqrt(n_exc),
    never against exact zero: "fat" if xi > 2 * stderr, "bounded" if
    xi < -2 * stderr, otherwise "exponential". Check that the shape is stable
    across a few nearby ``threshold_pct`` values before quoting it.
    """
    if not 0.0 < threshold_pct < 100.0:
        raise ValueError(f"threshold_pct must be in (0, 100), got {threshold_pct}")
    values = _clean_returns(returns)
    threshold = float(np.percentile(values, threshold_pct))
    exceedances = threshold - values[values < threshold]
    if exceedances.size < 2:
        raise ValueError(
            f"need at least 2 exceedances to fit a GPD, got {exceedances.size} at threshold_pct={threshold_pct}"
        )
    shape, scale = _gpd_fit_zero_location(exceedances)
    stderr = float(abs(1.0 + shape) / math.sqrt(exceedances.size))
    band = GPD_SHAPE_SIGNIFICANCE_SIGMAS * stderr
    tail_type = "fat" if shape > band else "bounded" if shape < -band else "exponential"
    return {
        "threshold": threshold,
        "n_exceedances": int(exceedances.size),
        "exceedance_rate": float(exceedances.size / values.size),
        "shape_xi": shape,
        "shape_stderr": stderr,
        "scale_sigma": scale,
        "tail_type": tail_type,
    }


def hill_tail_index(returns, k: int | None = None) -> dict:
    """Hill estimator of the loss-tail index alpha from the k largest losses.

    alpha < 2 means infinite variance in the tail (extremely fat); alpha around
    3-5 is typical for daily equity returns. ``k`` defaults to 5% of the sample.
    """
    losses = -_clean_returns(returns)
    losses = np.sort(losses[losses > 0])[::-1]
    if k is None:
        k = max(10, int(0.05 * (losses.size + 1)))
    if k < 2 or k + 1 > losses.size:
        raise ValueError(f"need k >= 2 and at least k + 1 positive losses, got k={k}, losses={losses.size}")
    logs = np.log(losses[:k] / losses[k])
    mean_log = float(logs.mean())
    alpha = 1.0 / mean_log if mean_log > 0 else float("inf")
    return {"alpha": alpha, "alpha_stderr": alpha / math.sqrt(k), "k": int(k)}


# --------------------------------------------------------------------------- stress tests


def stress_test(exposures: Mapping[str, float], scenarios: Mapping[str, Mapping[str, float]] | None = None) -> list[dict]:
    """Apply fractional price shocks to linear exposures (market values, signed).

    P&L = sum(exposure_i * shock_i); ``loss`` = -P&L (positive = money lost).
    Exposures without a shock in a scenario are listed in ``unshocked`` so a
    missing mapping is visible instead of silently counted as zero. Options and
    other non-linear positions need full revaluation (see options.py), not this.
    """
    scenarios = scenarios if scenarios is not None else HYPOTHETICAL_SCENARIOS
    results = []
    for name, shocks in scenarios.items():
        contributions = {k: float(v) * float(shocks[k]) for k, v in exposures.items() if k in shocks}
        pnl = float(sum(contributions.values()))
        results.append({
            "scenario": name,
            "pnl": pnl,
            "loss": -pnl,
            "contributions": contributions,
            "unshocked": sorted(k for k in exposures if k not in shocks),
        })
    return sorted(results, key=lambda r: r["loss"], reverse=True)


# --------------------------------------------------------------------------- VaR backtest


def kupiec_pof(n_obs: int, n_exceptions: int, confidence: float) -> dict:
    """Kupiec proportion-of-failures test for a VaR model.

    LR = -2 ln[(1-p)^(n-x) p^x / ((1-x/n)^(n-x) (x/n)^x)], chi-square(1) under H0,
    p-value = erfc(sqrt(LR / 2)). A p-value below 0.05 rejects the VaR model.
    """
    _validate_confidence(confidence)
    if n_obs < 1 or not 0 <= n_exceptions <= n_obs:
        raise ValueError("need n_obs >= 1 and 0 <= n_exceptions <= n_obs")
    p = 1.0 - confidence
    x, n = n_exceptions, n_obs
    phat = x / n

    def xlogy(a: float, b: float) -> float:
        return 0.0 if a == 0 else a * math.log(b)

    log_h0 = xlogy(n - x, 1.0 - p) + xlogy(x, p)
    log_h1 = xlogy(n - x, 1.0 - phat) + xlogy(x, phat)
    lr = max(0.0, -2.0 * (log_h0 - log_h1))
    return {
        "n_obs": n,
        "exceptions": x,
        "expected_exceptions": n * p,
        "exception_rate": phat,
        "lr_stat": lr,
        "p_value": math.erfc(math.sqrt(lr / 2.0)),
    }


def var_backtest(returns, var_forecasts, confidence: float) -> dict:
    """Count days where the realised loss exceeded the VaR forecast, then run Kupiec.

    ``var_forecasts`` is a scalar or an array aligned with ``returns`` and must
    be out-of-sample (estimated before each day). Positive-loss convention.
    """
    r = np.asarray(returns, dtype=float).ravel()
    v = np.broadcast_to(np.asarray(var_forecasts, dtype=float), r.shape)
    mask = np.isfinite(r) & np.isfinite(v)
    exceptions = int(np.sum(-r[mask] > v[mask]))
    return kupiec_pof(int(mask.sum()), exceptions, confidence)


# --------------------------------------------------------------------------- CLI


def _read_column(path: str, column: str | None) -> list[float]:
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError("empty CSV")
        col = column or reader.fieldnames[-1]
        if col not in reader.fieldnames:
            raise ValueError(f"column {col!r} not in {reader.fieldnames}")
        out = []
        for row in reader:
            try:
                out.append(float(row[col]))
            except (TypeError, ValueError):
                continue
    return out


def _report(args) -> dict:
    raw = np.asarray(_read_column(args.csv, args.column), dtype=float)
    if args.kind == "price":
        rets = simple_returns(raw)
        equity = raw
    else:
        rets = _clean_returns(raw)
        equity = np.cumprod(1.0 + rets)
    out = {"describe": describe_returns(rets, args.periods_per_year), "var": {}}
    for c in args.confidence:
        out["var"][str(c)] = {
            "historical_var": historical_var(rets, c),
            "historical_cvar": historical_cvar(rets, c),
            "parametric_var": parametric_var(rets, c),
            "parametric_cvar": parametric_cvar(rets, c),
        }
    dd = max_drawdown_analysis(equity)
    out["drawdown"] = dd
    try:
        out["gpd_tail"] = fit_gpd_tail(rets, args.threshold_pct)
    except ValueError as exc:
        out["gpd_tail"] = {"error": str(exc)}
    out["sign_convention"] = "losses are positive numbers; flip sign only when presenting"
    return out


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Market risk measures (positive-loss convention).")
    sub = parser.add_subparsers(dest="cmd", required=True)

    rep = sub.add_parser("report", help="VaR/CVaR, drawdown, tail fit from a CSV column")
    rep.add_argument("csv")
    rep.add_argument("--column", default=None, help="column name (default: last column)")
    rep.add_argument("--kind", choices=["price", "return"], default="price")
    rep.add_argument("--confidence", type=float, nargs="+", default=[0.95, 0.99])
    rep.add_argument("--threshold-pct", type=float, default=5.0)
    rep.add_argument("--periods-per-year", type=int, default=TRADING_DAYS_PER_YEAR)

    mc = sub.add_parser("mc", help="seeded GBM Monte Carlo summary")
    mc.add_argument("--s0", type=float, default=100.0)
    mc.add_argument("--mu", type=float, required=True)
    mc.add_argument("--sigma", type=float, required=True)
    mc.add_argument("--steps", type=int, default=TRADING_DAYS_PER_YEAR)
    mc.add_argument("--paths", type=int, default=10_000)
    mc.add_argument("--seed", type=int, required=True)
    mc.add_argument("--confidence", type=float, default=0.95)

    st = sub.add_parser("stress", help="linear stress test from JSON exposures")
    st.add_argument("--exposures", required=True, help='JSON file: {"equity": 600000, ...}')
    st.add_argument("--scenarios", default=None, help="JSON file: {name: {asset: shock}}; default built-ins")

    args = parser.parse_args(argv)
    if args.cmd == "report":
        result = _report(args)
    elif args.cmd == "mc":
        paths = monte_carlo_gbm(args.s0, args.mu, args.sigma, args.steps, args.paths, seed=args.seed)
        result = {"seed": args.seed, "n_steps": args.steps, **analyze_mc_results(paths, args.confidence)}
    else:
        with open(args.exposures, encoding="utf-8") as fh:
            exposures = json.load(fh)
        scenarios = None
        if args.scenarios:
            with open(args.scenarios, encoding="utf-8") as fh:
                scenarios = json.load(fh)
        result = stress_test(exposures, scenarios)
    json.dump(result, sys.stdout, indent=2, default=str)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
