#!/usr/bin/env python3
"""cap_table.py -- round-by-round cap table, option-pool and dilution calculator.

Models a sequence of priced equity rounds on a fully diluted share count and
shows, after each round: price per share, new shares issued, option-pool shares
created, ownership by holder and the change in percentage points. Optionally
splits an exit value across holders.

Option pool: a round may set a target pool size as a fraction of the
POST-round fully diluted share count.

  * timing "pre"  (the usual term-sheet "pool shuffle"): the new pool is
    created before the round and counted in the pre-money, so only the
    existing holders are diluted by it. Closed form, no approximation:
        S = existing fully diluted shares (including the existing pool E)
        V = pre-money, I = investment, p = target post-round pool fraction
        k = p * (V + I) / V
        X = max(0, (k * S - E) / (1 - k))        new pool shares
        P = V / (S + X)                           price per share
        N = I / P                                 new investor shares
    Then (E + X) / (S + X + N) == p exactly whenever X > 0.
  * timing "post": the pool is topped up after the round closes, so the new
    investor is diluted too:  X = max(0, (p * (S + N) - E) / (1 - p)),
    with P = V / S and N = I / P.
  * timing "none": no pool change.

Self-checks printed for every round: post-money equals price times post-round
shares (for "pre"/"none"), pool fraction equals the target when a pool was
created, and ownership sums to 100%.

Limitations of the round engine (stated in the output as well): no liquidation
preferences, participation or option exercise prices, and SAFEs, notes and
anti-dilution adjustments are not applied inside a round. Exit splits are
therefore an "everything converts to common" view, which overstates common
holders' proceeds in most real exits below the preference stack.

Instrument calculators (--instrument FILE, see --instrument-example) give the
numbers to feed into the round engine as holders:
  * SAFE, post-money (stacked): ownership_i = investment_i / cap_i;
        company capitalization C = pre_fd / (1 - sum ownership_i) over capped
        post-money SAFEs; cap price = cap_i / C; conversion price =
        min(cap price, round price x (1 - discount)); shares = investment / price.
  * SAFE, pre-money: cap price = cap / denominator (default pre-round fully
        diluted shares, excluding SAFEs and notes); conversion price =
        min(round price, cap price, round price x (1 - discount)).
  * Convertible note: balance = principal + interest (simple, or compounded
        annually or monthly over days / day count); conversion price =
        min(round price, cap / cap denominator, round price x (1 - discount)).
  * Option pool sizing: post basis (E + x) / (S + x + N) = p, so
        x = (p (S + N) - E) / (1 - p); pre basis x = (p S - E) / (1 - p);
        or a target built from a hiring plan (sum of grants plus a buffer).
  * Anti-dilution: broad-based (or narrow-based) weighted average
        CP2 = CP1 x (A + B) / (A + C), B = C x new price / CP1; full ratchet
        CP2 = new price. No adjustment unless the new price is below CP1.
These are numerical illustrations of the terms you enter. The signed documents
define the denominators and triggers; this is not legal or tax advice.

Standard library only. Python 3.8+.

Usage:
    python3 cap_table.py --example > rounds.json      # write the sample config
    python3 cap_table.py --config rounds.json
    python3 cap_table.py --config rounds.json --exit 60000000,250000000
    python3 cap_table.py --config rounds.json --pool-at-exit granted
    python3 cap_table.py --config rounds.json --csv > cap_table.csv
    python3 cap_table.py --config rounds.json --json
    python3 cap_table.py --self-test
    python3 cap_table.py --instrument-example > instruments.json
    python3 cap_table.py --instrument instruments.json [--json]

Exit code: 0 on success, 1 if a self-check fails, 2 on unusable input.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from typing import Any, Dict, List, Optional, Tuple

TOLERANCE = 1e-6

EXAMPLE_CONFIG: Dict[str, Any] = {
    "company": "Acme (illustrative)",
    "currency": "USD",
    "shareholders": [
        {"name": "Founder A", "class": "common", "shares": 4000000},
        {"name": "Founder B", "class": "common", "shares": 4000000},
        {"name": "Advisor", "class": "common", "shares": 200000},
    ],
    "rounds": [
        {"name": "Pre-seed", "pre_money": 4500000, "investment": 500000,
         "pool_target_post_pct": 0.10, "pool_timing": "pre", "investor": "Pre-seed investors"},
        {"name": "Seed", "pre_money": 9000000, "investment": 2000000,
         "pool_target_post_pct": 0.12, "pool_timing": "pre", "investor": "Seed investor"},
        {"name": "Series A", "pre_money": 38000000, "investment": 12000000,
         "pool_target_post_pct": 0.15, "pool_timing": "pre", "investor": "Series A investor"},
    ],
    "exit_values": [60000000, 150000000, 400000000],
}


class ConfigError(ValueError):
    """Raised for an input that cannot be modelled."""


def _num(value: Any, where: str, allow_zero: bool = True) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError("%s must be a number, got %r" % (where, value))
    if value < 0 or (not allow_zero and value == 0):
        raise ConfigError("%s must be %s, got %r" % (where, "positive" if not allow_zero else "non-negative", value))
    return float(value)


class CapTable:
    """Holders keyed by name; the option pool is a holder with class 'pool'."""

    POOL_NAME = "Option pool"

    def __init__(self) -> None:
        self.holders: List[Dict[str, Any]] = []

    def total(self) -> float:
        return sum(h["shares"] for h in self.holders)

    def pool(self) -> Dict[str, Any]:
        for h in self.holders:
            if h["class"] == "pool":
                return h
        h = {"name": self.POOL_NAME, "class": "pool", "shares": 0.0, "invested": 0.0}
        self.holders.append(h)
        return h

    def add(self, name: str, cls: str, shares: float, invested: float = 0.0) -> None:
        for h in self.holders:
            if h["name"] == name and h["class"] == cls:
                h["shares"] += shares
                h["invested"] += invested
                return
        self.holders.append({"name": name, "class": cls, "shares": shares, "invested": invested})

    def snapshot(self) -> List[Dict[str, Any]]:
        total = self.total()
        return [dict(h, pct=(h["shares"] / total if total else 0.0)) for h in self.holders]


def run_round(cap: CapTable, rnd: Dict[str, Any], idx: int) -> Dict[str, Any]:
    where = "rounds[%d]" % idx
    name = str(rnd.get("name") or "Round %d" % (idx + 1))
    V = _num(rnd.get("pre_money"), where + ".pre_money", allow_zero=False)
    I = _num(rnd.get("investment"), where + ".investment", allow_zero=False)
    p = float(rnd.get("pool_target_post_pct") or 0.0)
    if not 0.0 <= p < 1.0:
        raise ConfigError("%s.pool_target_post_pct must be in [0, 1), got %r" % (where, p))
    timing = str(rnd.get("pool_timing") or ("pre" if p > 0 else "none")).lower()
    if timing not in ("pre", "post", "none"):
        raise ConfigError("%s.pool_timing must be pre, post or none" % where)
    investor = str(rnd.get("investor") or "%s investor" % name)

    before = {(h["name"], h["class"]): h["shares"] for h in cap.holders}
    before_total = cap.total()
    S = cap.total()
    if S <= 0:
        raise ConfigError("cap table is empty before %s" % name)
    E = cap.pool()["shares"]
    pool_created = 0.0

    if timing == "pre" and p > 0:
        k = p * (V + I) / V
        if k >= 1.0:
            raise ConfigError("%s: pool target %.1f%% is unreachable at this pre-money and investment" % (name, p * 100))
        X = max(0.0, (k * S - E) / (1.0 - k))
        cap.pool()["shares"] += X
        pool_created = X
        price = V / (S + X)
        N = I / price
        cap.add(investor, "preferred", N, I)
    else:
        price = V / S
        N = I / price
        cap.add(investor, "preferred", N, I)
        if timing == "post" and p > 0:
            T = cap.total()
            X = max(0.0, (p * T - E) / (1.0 - p))
            cap.pool()["shares"] += X
            pool_created = X

    total_after = cap.total()
    post_money = V + I
    checks: List[Tuple[str, bool, str]] = []
    if timing in ("pre", "none"):
        implied = price * total_after
        ok = abs(implied - post_money) <= TOLERANCE * max(1.0, post_money)
        checks.append(("post-money = price x post-round shares", ok,
                       "%.2f vs %.2f" % (implied, post_money)))
    if pool_created > 0:
        actual_p = cap.pool()["shares"] / total_after
        ok = abs(actual_p - p) <= 1e-9
        checks.append(("pool % = target", ok, "%.6f vs %.6f" % (actual_p, p)))
    pct_sum = sum(h["pct"] for h in cap.snapshot())
    checks.append(("ownership sums to 100%", abs(pct_sum - 1.0) <= 1e-9, "%.9f" % pct_sum))

    rows = []
    for h in cap.snapshot():
        prev = before.get((h["name"], h["class"]))
        prev_pct = (prev / before_total) if (prev is not None and before_total) else None
        rows.append({
            "holder": h["name"], "class": h["class"], "shares": h["shares"],
            "pct": h["pct"], "invested": h["invested"],
            "delta_pp": (h["pct"] - prev_pct) * 100.0 if prev_pct is not None else None,
        })
    return {
        "round": name, "pre_money": V, "investment": I, "post_money": post_money,
        "pool_timing": timing, "pool_target_post_pct": p, "price_per_share": price,
        "new_investor_shares": N, "pool_shares_created": pool_created,
        "total_shares": total_after, "rows": rows,
        "checks": [{"check": c, "ok": ok, "detail": d} for c, ok, d in checks],
    }


def exit_split(cap: CapTable, exit_value: float, pool_mode: str) -> Dict[str, Any]:
    """Split an exit value pro rata; 'exclude' leaves unissued pool out, 'granted' pays it."""
    holders = [h for h in cap.holders if h["shares"] > 0]
    if pool_mode == "exclude":
        holders = [h for h in holders if h["class"] != "pool"]
    denom = sum(h["shares"] for h in holders)
    rows = []
    for h in holders:
        proceeds = exit_value * h["shares"] / denom if denom else 0.0
        rows.append({
            "holder": h["name"], "class": h["class"], "pct": h["shares"] / denom if denom else 0.0,
            "proceeds": proceeds, "invested": h["invested"],
            "moic": (proceeds / h["invested"]) if h["invested"] > 0 else None,
        })
    total = sum(r["proceeds"] for r in rows)
    return {"exit_value": exit_value, "pool_at_exit": pool_mode, "rows": rows,
            "check_proceeds_sum": abs(total - exit_value) <= TOLERANCE * max(1.0, exit_value)}


def build(config: Dict[str, Any], pool_mode: str, exits: Optional[List[float]]) -> Dict[str, Any]:
    if not isinstance(config, dict):
        raise ConfigError("config must be a JSON object")
    cap = CapTable()
    holders = config.get("shareholders")
    if not isinstance(holders, list) or not holders:
        raise ConfigError("'shareholders' must be a non-empty list")
    for i, h in enumerate(holders):
        if not isinstance(h, dict) or not h.get("name"):
            raise ConfigError("shareholders[%d] needs a name" % i)
        cls = str(h.get("class") or "common").lower()
        shares = _num(h.get("shares"), "shareholders[%d].shares" % i)
        if cls == "pool":
            cap.pool()["shares"] += shares
        else:
            cap.add(str(h["name"]), cls, shares, float(h.get("invested") or 0.0))
    rounds = config.get("rounds") or []
    if not isinstance(rounds, list):
        raise ConfigError("'rounds' must be a list")
    results = [run_round(cap, r, i) for i, r in enumerate(rounds)]
    exit_values = exits if exits is not None else [float(v) for v in (config.get("exit_values") or [])]
    exits_out = [exit_split(cap, v, pool_mode) for v in exit_values]
    ok = all(c["ok"] for r in results for c in r["checks"]) and all(e["check_proceeds_sum"] for e in exits_out)
    return {"company": config.get("company"), "currency": config.get("currency") or "",
            "rounds": results, "exits": exits_out, "all_checks_pass": ok,
            "limitations": ("No liquidation preferences, participation or option exercise prices are "
                            "modelled, and SAFEs, notes and anti-dilution are not applied inside a round "
                            "(compute them with --instrument and add the shares as holders); exit splits "
                            "assume everything converts to common.")}


# ---------------------------------------------------------------------------
# Instrument calculators: SAFE, convertible note, option pool sizing, anti-dilution
# ---------------------------------------------------------------------------

RELIANCE = ("Numerical illustration of the terms entered; the signed documents define denominators, "
            "triggers and exclusions. This is not legal advice and not tax advice: confirm with counsel before relying on it.")

INSTRUMENT_EXAMPLE: Dict[str, Any] = {
    "currency": "USD",
    "items": [
        {"calc": "safe", "pre_fd_shares": 10000000, "round_price": 0.7,
         "safes": [{"name": "SAFE A", "kind": "post", "investment": 1000000, "cap": 10000000, "discount": 0.2},
                   {"name": "SAFE B", "kind": "post", "investment": 500000, "cap": 5000000}]},
        {"calc": "safe", "pre_fd_shares": 9000000, "round_price": 1.0,
         "safes": [{"name": "Pre-money SAFE", "kind": "pre", "investment": 500000, "cap": 4500000,
                    "discount": 0.2}]},
        {"calc": "note", "name": "Bridge note", "principal": 100000, "annual_rate": 0.08, "days": 365,
         "compounding": "simple", "cap": 5000000, "cap_denominator": 5000000, "round_price": 2.0,
         "discount": 0.2},
        {"calc": "pool", "fd_shares": 10000000, "existing_pool": 500000, "target": 0.10, "basis": "post",
         "new_money_shares": 2000000},
        {"calc": "pool_hires", "buffer": 0.02,
         "hires": [{"role": "VP Engineering", "count": 1, "pct_each": 0.015},
                   {"role": "Senior engineer", "count": 4, "pct_each": 0.004}]},
        {"calc": "anti_dilution", "method": "broad", "old_price": 1.0, "new_price": 0.5,
         "new_shares": 2000000, "a_shares": 10000000, "preferred_shares": 3000000},
    ],
}


def _frac(value: Any, where: str, default: float = 0.0) -> float:
    if value is None:
        return default
    v = _num(value, where)
    if v >= 1.0:
        raise ConfigError("%s must be in [0, 1), got %r" % (where, value))
    return v


def _opt_pos(value: Any, where: str) -> Optional[float]:
    return None if value is None else _num(value, where, allow_zero=False)


def _pick_price(candidates: List[Tuple[str, Optional[float]]]) -> Tuple[float, str]:
    valid = [(p, n) for n, p in candidates if p is not None]
    price, basis = min(valid)
    return price, basis


def convert_safes(pre_fd_shares: float, safes: List[Dict[str, Any]],
                  round_price: Optional[float] = None) -> Dict[str, Any]:
    """Shares each SAFE converts into at a priced round (pre- and post-money SAFEs)."""
    S = _num(pre_fd_shares, "pre_fd_shares", allow_zero=False)
    rp = _opt_pos(round_price, "round_price")
    if not isinstance(safes, list) or not safes:
        raise ConfigError("'safes' must be a non-empty list")
    warnings: List[str] = []
    parsed = []
    for i, sf in enumerate(safes):
        where = "safes[%d]" % i
        if not isinstance(sf, dict):
            raise ConfigError("%s must be an object" % where)
        kind = str(sf.get("kind") or "post").lower()
        if kind not in ("post", "pre"):
            raise ConfigError("%s.kind must be 'post' or 'pre', got %r" % (where, kind))
        inv = _num(sf.get("investment"), where + ".investment", allow_zero=False)
        cap = _opt_pos(sf.get("cap"), where + ".cap")
        disc = _frac(sf.get("discount"), where + ".discount")
        if cap is None and rp is None:
            raise ConfigError("%s is uncapped: it needs round_price to convert" % where)
        if cap is None:
            warnings.append("%s is uncapped: its ownership is unknown until the round is priced." % where)
        parsed.append({"name": str(sf.get("name") or "SAFE %d" % (i + 1)), "kind": kind, "investment": inv,
                       "cap": cap, "discount": disc, "cap_denominator": sf.get("cap_denominator")})
    owned = sum(p["investment"] / p["cap"] for p in parsed if p["kind"] == "post" and p["cap"])
    if owned >= 1.0:
        raise ConfigError("post-money SAFEs claim %.1f%% at their caps: 100%% or more is impossible" % (owned * 100))
    C = S / (1.0 - owned)
    if rp is None:
        warnings.append("No round price given: SAFEs are shown converting at the cap price; a lower "
                        "round price or a discount would give more shares.")
    out = []
    for p in parsed:
        cap_price = None
        own_at_cap = None
        if p["cap"]:
            if p["kind"] == "post":
                cap_price = p["cap"] / C
                own_at_cap = p["investment"] / p["cap"]
            else:
                denom = S if p["cap_denominator"] is None else _num(p["cap_denominator"], p["name"] + ".cap_denominator",
                                                                     allow_zero=False)
                cap_price = p["cap"] / denom
        disc_price = rp * (1.0 - p["discount"]) if (rp is not None and p["discount"] > 0) else None
        # The holder gets the most shares: lowest of cap price, discount price and the round price itself.
        price, basis = _pick_price([("cap", cap_price), ("discount", disc_price), ("round", rp)])
        out.append({"name": p["name"], "kind": p["kind"], "investment": p["investment"], "cap": p["cap"],
                    "discount": p["discount"], "ownership_at_cap": own_at_cap, "cap_price": cap_price,
                    "discount_price": disc_price, "round_price": rp, "conversion_price": price,
                    "price_basis": basis, "shares": p["investment"] / price})
    checks = []
    for o in out:
        if o["kind"] == "post" and o["price_basis"] == "cap":
            checks.append(abs(o["shares"] / C - o["ownership_at_cap"]) <= 1e-9)
    return {"calc": "safe", "pre_fd_shares": S, "company_capitalization": C,
            "post_money_safe_ownership": owned, "safes": out,
            "total_safe_shares": sum(o["shares"] for o in out),
            "checks_pass": all(checks), "warnings": warnings}


def convert_note(principal: Any, annual_rate: Any, days: Any, day_count: Any = 365,
                 compounding: str = "simple", cap: Any = None, cap_denominator: Any = None,
                 round_price: Any = None, discount: Any = None, interest_converts: bool = True,
                 name: str = "Note") -> Dict[str, Any]:
    """Accrued balance and conversion shares of a convertible note at a qualified financing."""
    P = _num(principal, "principal", allow_zero=False)
    r = _num(annual_rate, "annual_rate")
    d = _num(days, "days")
    basis = _num(day_count, "day_count", allow_zero=False)
    mode = str(compounding or "simple").lower()
    years = d / basis
    if mode == "simple":
        interest = P * r * years
    elif mode == "annual":
        interest = P * ((1.0 + r) ** years - 1.0)
    elif mode == "monthly":
        interest = P * ((1.0 + r / 12.0) ** (12.0 * years) - 1.0)
    else:
        raise ConfigError("compounding must be simple, annual or monthly, got %r" % compounding)
    rp = _opt_pos(round_price, "round_price")
    if rp is None:
        raise ConfigError("a note converts at a priced round: round_price is required")
    cap_price = None
    if cap is not None:
        c = _num(cap, "cap", allow_zero=False)
        if cap_denominator is None:
            raise ConfigError("cap needs cap_denominator (the share count the note defines)")
        cap_price = c / _num(cap_denominator, "cap_denominator", allow_zero=False)
    disc = _frac(discount, "discount")
    disc_price = rp * (1.0 - disc) if disc > 0 else None
    price, basis_name = _pick_price([("round", rp), ("cap", cap_price), ("discount", disc_price)])
    balance = P + interest if interest_converts else P
    return {"calc": "note", "name": name, "principal": P, "annual_rate": r, "days": d, "compounding": mode,
            "interest": interest, "conversion_balance": balance,
            "interest_not_converted": 0.0 if interest_converts else interest,
            "cap_price": cap_price, "discount_price": disc_price, "round_price": rp,
            "conversion_price": price, "price_basis": basis_name, "shares": balance / price, "warnings": []}


def pool_topup(fd_shares: Any, existing_pool: Any, target: Any, basis: str = "post",
               new_money_shares: Any = 0) -> Dict[str, Any]:
    """New pool shares x so the unallocated pool equals target on the chosen basis."""
    S = _num(fd_shares, "fd_shares", allow_zero=False)
    E = _num(existing_pool, "existing_pool")
    p = _num(target, "target")
    if not 0.0 <= p < 1.0:
        raise ConfigError("target must be in [0, 1), got %r" % target)
    N = _num(new_money_shares, "new_money_shares")
    b = str(basis or "post").lower()
    if b == "post":
        denom_before = S + N
    elif b == "pre":
        denom_before = S
        if N:
            raise ConfigError("new_money_shares is only used with basis 'post'")
    else:
        raise ConfigError("basis must be 'post' or 'pre', got %r" % basis)
    x = max(0.0, (p * denom_before - E) / (1.0 - p))
    actual = (E + x) / (denom_before + x)
    return {"calc": "pool", "basis": b, "fd_shares": S, "existing_pool": E, "new_money_shares": N,
            "target": p, "topup_shares": x, "pool_pct_after": actual,
            "check_target": x == 0.0 or abs(actual - p) <= 1e-9,
            "warnings": (["Existing pool already meets the target; no top-up."] if x == 0.0 else [])}


def pool_from_hires(hires: List[Dict[str, Any]], buffer: Any = 0.0) -> Dict[str, Any]:
    """Pool target from a hiring plan: sum of planned grants (as % of fully diluted) plus a buffer."""
    if not isinstance(hires, list) or not hires:
        raise ConfigError("'hires' must be a non-empty list")
    rows = []
    for i, h in enumerate(hires):
        where = "hires[%d]" % i
        if not isinstance(h, dict):
            raise ConfigError("%s must be an object" % where)
        n = _num(h.get("count"), where + ".count", allow_zero=False)
        pct = _frac(h.get("pct_each"), where + ".pct_each")
        rows.append({"role": str(h.get("role") or "role %d" % (i + 1)), "count": n, "pct_each": pct,
                     "pct_total": n * pct})
    grants = sum(r["pct_total"] for r in rows)
    buf = _frac(buffer, "buffer")
    target = grants + buf
    if target >= 1.0:
        raise ConfigError("planned grants plus buffer reach %.1f%%: not a usable pool" % (target * 100))
    warnings = []
    if target > 0.25:
        warnings.append("Pool target above 25%: unusually large for an early-stage round; check the plan.")
    return {"calc": "pool_hires", "hires": rows, "grants_pct": grants, "buffer": buf, "target_pct": target,
            "warnings": warnings}


def anti_dilution(method: str, old_price: Any, new_price: Any, new_shares: Any, a_shares: Any = None,
                  preferred_shares: Any = None) -> Dict[str, Any]:
    """Adjusted conversion price after a down round (weighted average or full ratchet)."""
    m = str(method or "").lower().replace("-", "_")
    if m in ("broad", "broad_based", "bbwa"):
        m = "broad"
    elif m in ("narrow", "narrow_based"):
        m = "narrow"
    elif m not in ("full_ratchet",):
        raise ConfigError("method must be broad, narrow or full_ratchet, got %r" % method)
    cp1 = _num(old_price, "old_price", allow_zero=False)
    np_ = _num(new_price, "new_price", allow_zero=False)
    c = _num(new_shares, "new_shares", allow_zero=False)
    warnings: List[str] = []
    A = None
    if m in ("broad", "narrow"):
        if a_shares is None:
            raise ConfigError("%s weighted average needs a_shares (%s)" % (
                m, "fully diluted shares before the issue" if m == "broad" else "the class's shares outstanding"))
        A = _num(a_shares, "a_shares", allow_zero=False)
    adjusted = np_ < cp1
    if not adjusted:
        cp2 = cp1
    elif m == "full_ratchet":
        cp2 = np_
        warnings.append("Full ratchet: the conversion price drops to the new price whatever the round size; "
                        "high impact on founders and common holders.")
    else:
        B = c * np_ / cp1
        cp2 = cp1 * (A + B) / (A + c)
    out: Dict[str, Any] = {"calc": "anti_dilution", "method": m, "old_price": cp1, "new_price": np_,
                           "new_shares": c, "a_shares": A, "adjusted": adjusted,
                           "new_conversion_price": cp2, "conversion_ratio": cp1 / cp2,
                           "conversion_shares": None, "extra_shares": None, "warnings": warnings}
    if preferred_shares is not None:
        pref = _num(preferred_shares, "preferred_shares")
        out["conversion_shares"] = pref * cp1 / cp2
        out["extra_shares"] = out["conversion_shares"] - pref
    return out


def run_instruments(spec: Any) -> Dict[str, Any]:
    """Run a list of instrument calculations ({"items": [...]} or a bare list)."""
    currency = ""
    items = spec
    if isinstance(spec, dict):
        currency = str(spec.get("currency") or "")
        items = spec.get("items")
    if not isinstance(items, list) or not items:
        raise ConfigError("instrument file needs a non-empty list (or an object with 'items')")
    results = []
    for i, it in enumerate(items):
        if not isinstance(it, dict):
            raise ConfigError("items[%d] must be an object" % i)
        calc = it.get("calc")
        kw = {k: v for k, v in it.items() if k != "calc"}
        try:
            if calc == "safe":
                res = convert_safes(kw.get("pre_fd_shares"), kw.get("safes"), kw.get("round_price"))
            elif calc == "note":
                allowed = ("principal", "annual_rate", "days", "day_count", "compounding", "cap",
                           "cap_denominator", "round_price", "discount", "interest_converts", "name")
                res = convert_note(**{k: v for k, v in kw.items() if k in allowed})
            elif calc == "pool":
                res = pool_topup(kw.get("fd_shares"), kw.get("existing_pool", 0), kw.get("target"),
                                 kw.get("basis", "post"), kw.get("new_money_shares", 0))
            elif calc == "pool_hires":
                res = pool_from_hires(kw.get("hires"), kw.get("buffer", 0.0))
            elif calc == "anti_dilution":
                res = anti_dilution(kw.get("method"), kw.get("old_price"), kw.get("new_price"),
                                    kw.get("new_shares"), kw.get("a_shares"), kw.get("preferred_shares"))
            else:
                raise ConfigError("calc must be safe, note, pool, pool_hires or anti_dilution, got %r" % calc)
        except TypeError as err:
            raise ConfigError("items[%d]: %s" % (i, err))
        except ConfigError as err:
            raise ConfigError("items[%d]: %s" % (i, err))
        results.append(res)
    return {"currency": currency, "results": results, "reliance": RELIANCE}


def render_instruments(res: Dict[str, Any]) -> str:
    cur = res["currency"]
    out = ["=" * 78, "INSTRUMENT CALCULATIONS" + (" (%s)" % cur if cur else ""), "=" * 78]
    for r in res["results"]:
        out.append("")
        c = r["calc"]
        if c == "safe":
            head = "SAFE conversion: pre-round FD shares %s" % "{:,.0f}".format(r["pre_fd_shares"])
            if r["post_money_safe_ownership"] > 0:
                head += ", company capitalization %s" % "{:,.0f}".format(r["company_capitalization"])
            out.append(head)
            for s in r["safes"]:
                out.append("  %-22.22s %-4s invest %s  price %.6f (%s)  shares %s" % (
                    s["name"], s["kind"], _money(s["investment"], cur), s["conversion_price"], s["price_basis"],
                    "{:,.0f}".format(s["shares"])))
        elif c == "note":
            out.append("Convertible note %s: balance %s (interest %s, %s)  price %.6f (%s)  shares %s" % (
                r["name"], _money(r["conversion_balance"], cur), _money(r["interest"], cur), r["compounding"],
                r["conversion_price"], r["price_basis"], "{:,.0f}".format(r["shares"])))
        elif c == "pool":
            out.append("Option pool top-up (%s basis): %s new shares, pool %.2f%% (target %.2f%%)" % (
                r["basis"], "{:,.0f}".format(r["topup_shares"]), r["pool_pct_after"] * 100, r["target"] * 100))
        elif c == "pool_hires":
            out.append("Pool from hiring plan: grants %.2f%% + buffer %.2f%% = target %.2f%%" % (
                r["grants_pct"] * 100, r["buffer"] * 100, r["target_pct"] * 100))
        elif c == "anti_dilution":
            line = "Anti-dilution (%s): conversion price %.6f -> %.6f" % (
                r["method"], r["old_price"], r["new_conversion_price"])
            if r["extra_shares"] is not None:
                line += ", extra shares on conversion %s" % "{:,.0f}".format(r["extra_shares"])
            out.append(line)
        for w in r.get("warnings", []):
            out.append("  note: " + w)
    out.append("")
    out.append("Reliance: " + res["reliance"])
    return "\n".join(out)


def _money(x: float, cur: str) -> str:
    return ("%s %s" % (cur, "{:,.0f}".format(x))).strip()


def render_text(res: Dict[str, Any]) -> str:
    cur = res["currency"]
    out: List[str] = []
    out.append("=" * 78)
    out.append("CAP TABLE AND DILUTION%s" % (" -- " + res["company"] if res.get("company") else ""))
    out.append("=" * 78)
    for r in res["rounds"]:
        out.append("")
        out.append("%s  (pool timing: %s)" % (r["round"].upper(), r["pool_timing"]))
        out.append("-" * 78)
        out.append("  Pre-money %s | Investment %s | Post-money %s"
                   % (_money(r["pre_money"], cur), _money(r["investment"], cur), _money(r["post_money"], cur)))
        out.append("  Price/share %.4f | New investor shares %s | Pool created %s | Total FD shares %s"
                   % (r["price_per_share"], "{:,.0f}".format(r["new_investor_shares"]),
                      "{:,.0f}".format(r["pool_shares_created"]), "{:,.0f}".format(r["total_shares"])))
        out.append("  %-26s %-10s %14s %9s %11s %14s" % ("Holder", "Class", "Shares", "FD %", "Change pp", "Invested"))
        for row in r["rows"]:
            delta = "new" if row["delta_pp"] is None else "%+.2f" % row["delta_pp"]
            out.append("  %-26.26s %-10s %14s %8.2f%% %11s %14s" % (
                row["holder"], row["class"], "{:,.0f}".format(row["shares"]), row["pct"] * 100,
                delta, _money(row["invested"], cur) if row["invested"] else "-"))
        for c in r["checks"]:
            out.append("  [%s] %s (%s)" % ("OK" if c["ok"] else "FAIL", c["check"], c["detail"]))
    for e in res["exits"]:
        out.append("")
        out.append("EXIT AT %s  (unissued pool: %s)" % (_money(e["exit_value"], cur), e["pool_at_exit"]))
        out.append("-" * 78)
        out.append("  %-26s %9s %18s %14s %8s" % ("Holder", "Share %", "Proceeds", "Invested", "MOIC"))
        for row in e["rows"]:
            moic = "-" if row["moic"] is None else "%.2fx" % row["moic"]
            out.append("  %-26.26s %8.2f%% %18s %14s %8s" % (
                row["holder"], row["pct"] * 100, _money(row["proceeds"], cur),
                _money(row["invested"], cur) if row["invested"] else "-", moic))
        out.append("  [%s] proceeds sum to exit value" % ("OK" if e["check_proceeds_sum"] else "FAIL"))
    out.append("")
    out.append("ALL CHECKS: %s" % ("PASS" if res["all_checks_pass"] else "FAIL"))
    out.append("Limitations: " + res["limitations"])
    return "\n".join(out)


def render_csv(res: Dict[str, Any]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["round", "holder", "class", "shares", "fd_pct", "change_pp", "invested",
                "pre_money", "post_money", "price_per_share"])
    for r in res["rounds"]:
        for row in r["rows"]:
            w.writerow([r["round"], row["holder"], row["class"], round(row["shares"], 4),
                        round(row["pct"] * 100, 6),
                        "" if row["delta_pp"] is None else round(row["delta_pp"], 6),
                        round(row["invested"], 2), round(r["pre_money"], 2), round(r["post_money"], 2),
                        round(r["price_per_share"], 6)])
    return buf.getvalue()


def self_test() -> int:
    """Check the closed-form pool shuffle and the exit split on known inputs."""
    cfg = {"shareholders": [{"name": "F", "class": "common", "shares": 1000000}],
           "rounds": [{"name": "R1", "pre_money": 8000000, "investment": 2000000,
                       "pool_target_post_pct": 0.10, "pool_timing": "pre"}]}
    res = build(cfg, "exclude", [10000000])
    r = res["rounds"][0]
    # Hand solution: k = 0.1*10/8 = 0.125, X = 0.125*1e6/0.875 = 142857.142857...
    expected_x = 0.125 * 1000000 / 0.875
    tests = [
        ("pool shares", abs(r["pool_shares_created"] - expected_x) < 1e-6),
        ("price", abs(r["price_per_share"] - 8000000 / (1000000 + expected_x)) < 1e-9),
        ("all checks", res["all_checks_pass"]),
        ("investor owns 20%", abs(next(x for x in r["rows"] if x["class"] == "preferred")["pct"] - 0.2) < 1e-9),
    ]
    post = build({"shareholders": [{"name": "F", "class": "common", "shares": 900000},
                                   {"name": "pool", "class": "pool", "shares": 100000}],
                  "rounds": [{"name": "R1", "pre_money": 9000000, "investment": 1000000,
                              "pool_target_post_pct": 0.15, "pool_timing": "post"}]}, "granted", [5000000])
    rp = post["rounds"][0]
    pool_pct = [x for x in rp["rows"] if x["class"] == "pool"][0]["pct"]
    tests.append(("post-timing pool target", abs(pool_pct - 0.15) < 1e-9))
    tests.append(("granted exit sums", post["exits"][0]["check_proceeds_sum"]))
    # Instrument calculators, hand solutions: two post-money SAFEs at 10% each on 10M shares -> 12.5M;
    # note 100k at 8% simple for a year -> 108k at the 1.00 cap price; BBWA 1.00 -> 11/12.
    sres = convert_safes(10000000, [{"kind": "post", "investment": 1000000, "cap": 10000000},
                                    {"kind": "post", "investment": 500000, "cap": 5000000}])
    tests.append(("stacked post-money SAFEs", abs(sres["company_capitalization"] - 12500000) < 1e-6
                  and abs(sres["total_safe_shares"] - 2500000) < 1e-6))
    nres = convert_note(100000, 0.08, 365, cap=5000000, cap_denominator=5000000, round_price=2.0, discount=0.2)
    tests.append(("note conversion", abs(nres["shares"] - 108000) < 1e-6))
    ares = anti_dilution("broad", 1.0, 0.5, 2000000, a_shares=10000000)
    tests.append(("broad-based weighted average", abs(ares["new_conversion_price"] - 11.0 / 12.0) < 1e-12))
    pres = pool_topup(10000000, 500000, 0.10, "post", 2000000)
    tests.append(("pool top-up post basis", pres["check_target"]))
    failed = [n for n, ok in tests if not ok]
    for n, ok in tests:
        print("[%s] %s" % ("OK" if ok else "FAIL", n))
    return 1 if failed else 0


def parse_exits(text: Optional[str]) -> Optional[List[float]]:
    if not text:
        return None
    vals = []
    for part in text.split(","):
        part = part.strip().replace("_", "")
        if part:
            vals.append(float(part))
    return vals


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="cap_table.py",
                                 description="Round-by-round cap table, option-pool shuffle and dilution calculator.")
    ap.add_argument("--config", help="JSON config file (see --example)")
    ap.add_argument("--example", action="store_true", help="print the sample JSON config and exit")
    ap.add_argument("--exit", help="comma-separated exit values in currency units (overrides config)")
    ap.add_argument("--pool-at-exit", choices=["exclude", "granted"], default="exclude",
                    help="exclude unissued pool from the exit split (default) or treat it as granted")
    ap.add_argument("--csv", action="store_true", help="emit the round tables as CSV")
    ap.add_argument("--json", action="store_true", help="emit the full result as JSON")
    ap.add_argument("--self-test", action="store_true", help="run the built-in arithmetic checks")
    ap.add_argument("--instrument", metavar="FILE",
                    help="JSON list of SAFE, note, pool, pool_hires or anti_dilution calculations")
    ap.add_argument("--instrument-example", action="store_true", help="print a sample instrument file and exit")
    args = ap.parse_args(argv)

    if args.example:
        print(json.dumps(EXAMPLE_CONFIG, indent=2))
        return 0
    if args.instrument_example:
        print(json.dumps(INSTRUMENT_EXAMPLE, indent=2))
        return 0
    if args.self_test:
        return self_test()
    if args.instrument:
        try:
            with open(args.instrument, "r", encoding="utf-8") as fh:
                ires = run_instruments(json.load(fh))
        except (OSError, json.JSONDecodeError, ConfigError, ValueError) as err:
            sys.stderr.write("cap_table.py: %s\n" % err)
            return 2
        print(json.dumps(ires, indent=2) if args.json else render_instruments(ires))
        ok = all(r.get("checks_pass", True) and r.get("check_target", True) for r in ires["results"])
        return 0 if ok else 1
    if not args.config:
        ap.error("--config is required (or use --example / --self-test / --instrument)")
    try:
        with open(args.config, "r", encoding="utf-8") as fh:
            config = json.load(fh)
        res = build(config, args.pool_at_exit, parse_exits(args.exit))
    except (OSError, json.JSONDecodeError, ConfigError, ValueError) as err:
        sys.stderr.write("cap_table.py: %s\n" % err)
        return 2
    if args.json:
        print(json.dumps(res, indent=2))
    elif args.csv:
        sys.stdout.write(render_csv(res))
    else:
        print(render_text(res))
    return 0 if res["all_checks_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
