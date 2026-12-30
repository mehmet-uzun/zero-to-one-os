"""z2o-outreach-growth executor fake: scripted scenarios for tests and 'tick --dry-run'. No network, no files.

Scenario (account['fake'] or ctx.fake): {phase: answer or [answer, ...]} for the phases preflight, begin,
stage, execute, readback, post. An answer is an event name ('published', 'unconfirmed', 'rate_wait', ...),
or a dict {event, class, err, ref, ids, alarm}, or 'raise' (the call raises). Lists are consumed per call and
the last answer repeats. Defaults: every check passes and execute publishes with ref 'fake-<approval_id>'.
Every call is logged in .log; execute counts as the single mutation.
"""
import sq_exec
from sq_exec import outcome

DEFAULTS = {"preflight": "ok", "begin": "ok", "stage": "staged", "execute": "published", "readback": None,
            "post": None}


class FakeExecutor(sq_exec.Executor):
    name = "fake"

    def __init__(self, ctx, spec):
        sq_exec.Executor.__init__(self, ctx, spec)
        self.log = []
        self._pos = {}

    def scenario(self, snap):
        return dict(DEFAULTS, **(getattr(self.ctx, "fake", None) or (snap.get("account") or {}).get("fake") or {}))

    def _answer(self, snap, phase, default_ref=None):
        self.log.append((phase, snap.get("approval_id")))
        a = self.scenario(snap).get(phase)
        if isinstance(a, list):
            i = self._pos.get(phase, 0)
            self._pos[phase] = i + 1
            a = a[min(i, len(a) - 1)] if a else None
        if a is None:
            return None
        if a == "raise":
            raise RuntimeError("fake %s raised" % phase)
        if isinstance(a, str):
            a = {"event": a}
        d = dict(a)
        ev = d.pop("event")
        cls = d.pop("class", None)
        if ev in ("published", "scheduled_remote", "readback_match") and "ref" not in d and default_ref:
            d["ref"] = default_ref
        return outcome(ev, cls, **d)

    def render(self, unit):
        sf = sq_exec.sent_fields(unit, self.spec)
        fs = sq_exec.check_fields_sent(unit, self.spec, sorted(sf)) if self.spec.get("fields_sent") else []
        return {"sent_fields": sf, "fields_sent": fs, "payload": dict(sf)}

    def steps(self, unit):
        try:
            return sq_exec.steps_for(self.spec, unit.get("kind"))
        except sq_exec.RenderError:
            return [{"name": "fake.mutation", "kind": "mutation"}]

    def preflight(self, snap):
        return self._answer(snap, "preflight") or outcome("ok")

    def begin(self, snap):
        return self._answer(snap, "begin") or outcome("ok", ids={})

    def stage(self, snap):
        return self._answer(snap, "stage")

    def execute(self, snap, prep):
        self.ctx.mark_mutation("fake.execute")
        return self._answer(snap, "execute", "fake-%s" % snap.get("approval_id"))

    def readback(self, snap, res):
        return self._answer(snap, "readback", "fake-%s" % snap.get("approval_id"))

    def post_mutation(self, snap, res):
        r = self._answer(snap, "post")
        return [r] if r else []

    def recent_posts(self, account, alias, since_epoch):
        """Read-only listing for the unledgered-post scan: scenario 'recent' [{ref, url, at}] (None: no list)."""
        posts = dict(DEFAULTS, **((account or {}).get("fake") or {})).get("recent")
        if posts is None:
            return None
        return [dict(p) for p in posts if not isinstance(p.get("at"), (int, float)) or p["at"] >= since_epoch]


EXECUTOR = FakeExecutor
