"""platform_profile.py: parametric limits shared by the outreach scripts.

All numbers are working assumptions for a professional-network style platform.
The platform does not publish exact limits and adjusts them per account, so every
value can be overridden with --profile profile.json (same keys as DEFAULT).
Evidence labels: "third-party" = vendor or community samples, "assumption" = our
conservative working number, "platform" = stated by the platform itself.
"""
import json
import sys

DEFAULT = {
    "name": "professional-network (default)",
    "weekly_invite_limit": 100,          # third-party observation; pending invites count
    "daily_manual_ceiling": 25,          # above this, per day, it stops being hand-written
    "refuse_daily": 40,                  # above this it is an automation plan
    "low_acceptance": 0.20,              # below this: stop, fix targeting
    "minutes_per_invite": 5,             # read their work, write the specific line, send
    "minutes_per_dm": 8,
    "minutes_per_comment": 6,
    "max_comments_per_account_per_week": 2,
    "caps": {                            # characters
        "request_note": {"free": 200, "premium": 300},
        "dm": {"free": 1800, "premium": 1800},
        "paid_message": {"free": 1900, "premium": 1900},
        "followup": {"free": 1200, "premium": 1200},
    },
    "dm_comfort": 600,
    "evidence": {
        "weekly_invite_limit": "third-party",
        "caps": "third-party",
        "low_acceptance": "assumption",
        "daily_manual_ceiling": "assumption",
        "refuse_daily": "assumption",
    },
}


def load(path=None):
    """Return DEFAULT merged with the JSON file at path (shallow, caps merged one level)."""
    prof = json.loads(json.dumps(DEFAULT))
    if not path:
        return prof
    try:
        with open(path, encoding="utf-8") as fh:
            extra = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot read profile {path}: {exc}", file=sys.stderr)
        sys.exit(4)
    for key, val in extra.items():
        if key == "caps" and isinstance(val, dict):
            for t, c in val.items():
                prof["caps"][t] = {**prof["caps"].get(t, {}), **c}
        else:
            prof[key] = val
    return prof
