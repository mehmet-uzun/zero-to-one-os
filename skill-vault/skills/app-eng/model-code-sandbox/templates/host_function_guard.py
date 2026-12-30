"""Pattern: expose a narrow, validated, audited, idempotent host function to sandboxed code.

Adapt the registry to your sandbox runtime's lookup mechanism (a dict of name -> callable).
Stdlib only. Run `python3 host_function_guard.py` for a self-check.
"""
import re
import time

_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_CALLS = {"count": 0}
MAX_CALLS = 200            # round-trip cap per session
MAX_RESULT_CHARS = 20_000  # keep results small before they cross the boundary
_IDEMPOTENCY = {}          # (name, key) -> result; use a durable store in production
AUDIT = []                 # replace with real logging


class HostPolicyError(ValueError):
    """The exception type name crosses into the sandbox; keep messages free of host details."""


def guarded(name, validate, *, side_effect=False):
    """Wrap fn: count calls, validate arguments, audit, enforce size, dedupe side effects."""
    def deco(fn):
        def wrapper(*args, idempotency_key=None, **kwargs):
            _CALLS["count"] += 1
            if _CALLS["count"] > MAX_CALLS:
                raise HostPolicyError("call limit reached")
            validate(*args, **kwargs)
            if side_effect:
                if not idempotency_key:
                    raise HostPolicyError("idempotency_key required")
                if (name, idempotency_key) in _IDEMPOTENCY:
                    return _IDEMPOTENCY[(name, idempotency_key)]
            result = fn(*args, **kwargs)
            if len(repr(result)) > MAX_RESULT_CHARS:
                raise HostPolicyError("result too large; narrow the request")
            if side_effect:
                _IDEMPOTENCY[(name, idempotency_key)] = result
            AUDIT.append({"t": time.time(), "name": name, "args": repr((args, kwargs))[:200]})
            return result
        wrapper.__name__ = name
        return wrapper
    return deco


def _validate_invoice_id(invoice_id):
    if not isinstance(invoice_id, str) or not _ID.match(invoice_id):
        raise HostPolicyError("invoice_id must match [A-Za-z0-9_-]{1,64}")


_FAKE_DB = {"inv-1": {"id": "inv-1", "total": 12.5}}


@guarded("get_invoice", _validate_invoice_id)
def get_invoice(invoice_id):
    # also check here that the effective caller may read this invoice
    row = _FAKE_DB.get(invoice_id)
    if row is None:
        raise HostPolicyError("not found")
    return dict(row)


REGISTRY = {"get_invoice": get_invoice}  # pass as the sandbox's external lookup


if __name__ == "__main__":
    assert REGISTRY["get_invoice"]("inv-1")["total"] == 12.5
    for bad in ("../etc/passwd", "x" * 100, 5):
        try:
            REGISTRY["get_invoice"](bad)
        except HostPolicyError:
            pass
        else:
            raise SystemExit("validation failed for %r" % (bad,))
    print("host_function_guard: ok")
