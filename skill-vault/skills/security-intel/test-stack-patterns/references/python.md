# Python (pytest)

## Layout and naming

```
tests/
  conftest.py        shared fixtures
  test_unit/ test_integration/ test_e2e/
```
Name: `test_<unit>_<scenario>_<expected>` (for example `test_create_user_with_duplicate_email_raises_conflict`). Arrange, act, assert. Tests independent and order-free.

## Core idioms

- Fixtures with cleanup via `yield`; `scope="session"` for expensive engines, function scope for sessions that roll back:
  ```python
  @pytest.fixture
  def db_session(db_engine):
      session = Session(bind=db_engine); yield session; session.rollback(); session.close()
  ```
- Parametrize with literal expectations: `@pytest.mark.parametrize("subtotal, expected", [(50.0, 0.0), (100.0, 5.0)])`; use `ids=` for readable names; `pytest.approx` for floats.
- Parameterized fixtures run the same test against several backends: `@pytest.fixture(params=["sqlite", "postgresql"])` with `request.param`.
- Errors: `with pytest.raises(ValueError, match="Cannot divide by zero")`.
- Markers: `slow`, `integration`, `skip`, `skipif`, `xfail(strict=True, reason="known bug #123")` (see Offline suite); select with `-m "not slow"`; register markers and use `--strict-markers`.
- Mocking: `unittest.mock` or `monkeypatch` at the boundary. Use `autospec=True` (or `create_autospec`) so a call with the wrong signature or a nonexistent method fails instead of silently passing.
- Retry logic: give the mock a `side_effect` list (two failures then success) and assert `call_count == 3`; also assert a permanent error is not retried and that the retry limit stops at `max_retries`.
- Time: freeze it (`freezegun.freeze_time`, or inject a clock) for expiry logic; use `move_to` to advance.
- Property-based: Hypothesis `@given(st.text())` for round-trips and invariants.
- Async: `pytest-asyncio` or anyio markers.

## Offline suite and contract tables

- Outbound guard in the root `conftest.py`: an autouse fixture patches `socket.socket.connect` to raise `ConnectionRefusedError` for any non-loopback address (`ipaddress.ip_address(host).is_loopback`, plus `localhost`) and points `HTTP_PROXY`/`HTTPS_PROXY` at a dead local port. A subprocess or bridge process the guard cannot see needs its credential env var removed in the same fixture.
- Network fake: an autouse fixture installs `respx` (httpx), `responses` (requests) or a local server answering by vendor; at teardown assert nothing was refused (`assert not network.refused`). Vendor fakes (payment, auth, LLM) are opt-in fixtures that register themselves on that network.
- Contract kit: one `tests/test_<thing>_contract.py` with `@pytest.mark.parametrize` over every vendor or dialect, the real client against the network fake; a new vendor is a new parameter.
- Make sleeps visible instead of slow: a fixture that replaces `time.sleep` and `asyncio.sleep` with a recorder returns the list of requested delays; assert on it for backoff logic.
- Known defect control: `@pytest.mark.xfail(strict=True, reason="bug #123: <what is wrong>")` on a test that asserts the correct behavior. With `strict=True` an unexpected pass fails the suite, which prompts removing the marker.
- Test isolation: per-test `tmp_path` for file storage (`settings.MEDIA_ROOT = tmp_path / "media"`), cache cleared in an autouse fixture, background tasks run inline (patch only the enqueue call, not the task body).

## Commands

```bash
pytest                                  pytest path/to/test_file.py::test_name
pytest -x --lf                          # stop at first failure, rerun last failed
pytest --cov=myapp --cov-report=term-missing --cov-fail-under=80
```

## Django and DRF (pytest-django)

- Fast profile for the test settings: `--reuse-db --nomigrations` in `pytest.ini`, a fast password hasher (MD5 only in test settings), in-memory SQLite when the code is database-agnostic (use the production engine when it is not), eager background tasks (`CELERY_TASK_ALWAYS_EAGER = True`, `EAGER_PROPAGATES = True`), console email backend, UTC timezone fixture.
- Database access: `@pytest.mark.django_db` or the `db` fixture; `client` and `api_client` for requests; `force_authenticate` for API tests; `mail.outbox` for emails; `override_settings` or the `settings` fixture for config.
- Data: factory_boy (`DjangoModelFactory`, `Sequence`, `SubFactory`, `LazyAttribute`, `post_generation`, `create_batch(n)`); parameters override defaults.
- Layers to test: models (validation, constraints, methods), serializers (valid, invalid, missing fields), views and viewsets (status, permissions, pagination, filters), mocked external services (patch where the name is used), one integration flow.
- Do not test Django or third-party internals; test permissions and authorization explicitly.
- Coverage hints per layer: models 90, serializers 85, views 80, services 90, utilities 80, overall 80.
