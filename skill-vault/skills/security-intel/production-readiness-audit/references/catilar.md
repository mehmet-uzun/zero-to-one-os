# Framework verification phases

Stack-specific commands for step 2 of the audit. Run the project's own configured commands first (package scripts, Makefile, CI workflow); use these only where the project defines nothing. The audit is read-only: use check, dry-run and plan modes, never auto-fix, apply or cache-writing modes in the user's checkout.

## Gate order (all stacks)

Run the phases in order. Each layer assumes the previous one passed.

1. **Environment and dependencies.** Runtime version, dependency manifest valid, required env vars named. A failure here stops everything: later results would be noise.
2. **Build.** A failing build stops the run.
3. **Static analysis.** Types and lint clean before spending time on tests.
4. **Tests and coverage.**
5. **Security and dependency audit.**
6. **Migrations** (dry run only).
7. **Deploy readiness**: production settings, health endpoints, workers and schedulers.
8. **Diff review** since the last deployed ref.

Dependency audits (`npm audit`, `pip-audit`, `composer audit`) send the dependency list, not the source, to an advisory service. Ask once before running them; if the user declines, mark the phase `SKIPPED (no consent)`.

Capture each checker's exit code before any parser or `tail` runs; a parser's status is not the checker's result. A tool that is missing is `SKIPPED` with the reason; an executed tool that fails (including exit 127) is `FAIL`; a capture failure is `ERROR`.

## Coverage targets

| Scope | Target |
|---|---|
| Overall line coverage | 80% |
| Branch coverage | 70% |
| Domain models and services | 90% |
| Serializers and DTO mapping | 85% |
| Views, controllers, handlers | 80% |
| Auth and payment paths | Every branch exercised, including failure paths |

Coverage below target is a high item, not a blocker, unless the uncovered code is a launch-critical path.

## JavaScript / TypeScript

```bash
npm run build 2>&1 | tail -20                 # or pnpm build / yarn build
npx --no-install tsc --noEmit 2>&1 | head -30
npm run lint 2>&1 | head -30
npm test -- --coverage 2>&1 | tail -50
npm audit --omit=dev --audit-level=high       # sends the dependency list to the registry: ask first
git diff --stat "$LAST"..HEAD
```

`--no-install` stops `npx` from downloading a package that is not already installed.

## Python (generic)

```bash
python --version                              # matches the project's requires-python
pyright . 2>&1 | head -30                     # or: mypy .
ruff check . 2>&1 | head -30                  # no --fix during an audit
pytest --cov --cov-report=term-missing
pip-audit                                     # if installed; queries an advisory service: ask first
```

## Django

```bash
python manage.py check --deploy               # deployment security settings
python manage.py makemigrations --check --dry-run   # model changes without a migration
python manage.py showmigrations               # unapplied migrations
python manage.py migrate --plan               # dry run: what would apply, in what order
pytest --cov=<apps> --cov-report=term-missing
bandit -r . -q                                # if installed
```

Production settings, checked programmatically with the production settings module:

```bash
DJANGO_SETTINGS_MODULE=<project>.settings.production python - <<'EOF'
import django; django.setup()
from django.conf import settings as s
checks = {
    "DEBUG is False": not s.DEBUG,
    "SECRET_KEY set and long": bool(s.SECRET_KEY) and len(s.SECRET_KEY) > 30,
    "ALLOWED_HOSTS set": len(s.ALLOWED_HOSTS) > 0,
    "HTTPS redirect": getattr(s, "SECURE_SSL_REDIRECT", False),
    "HSTS enabled": getattr(s, "SECURE_HSTS_SECONDS", 0) > 0,
    "Not SQLite": s.DATABASES["default"]["ENGINE"] != "django.db.backends.sqlite3",
}
for name, ok in checks.items():
    print(("PASS " if ok else "FAIL ") + name)
EOF
```

Diff review greps: debugger and debug leftovers.

```bash
git diff "$LAST"..HEAD | grep -nE '^\+.*(import pdb|breakpoint\(\)|DEBUG = True|print\()'
```

## Laravel

Environment and Composer are a blocking gate: stop on failure.

```bash
php -v && composer --version && php artisan --version
composer validate
vendor/bin/pint --test
vendor/bin/phpstan analyse                    # or vendor/bin/psalm
php artisan test                              # CI: XDEBUG_MODE=coverage php artisan test --coverage
composer audit                                # queries the package advisory service: ask first
php artisan migrate --pretend                 # SQL that would run, nothing applied
php artisan migrate:status
php artisan schedule:list
php artisan queue:failed
```

- `.env` has the required keys, `APP_DEBUG=false` and `APP_ENV` matches the target.
- Every migration has a working `down()`; destructive ones have a backup and a two-step plan.
- Cache warmups (`config:cache`, `route:cache`, `view:cache`) belong in CI or staging, not the user's checkout; they must succeed with production config.
- `storage/` and `bootstrap/cache/` writable in the target environment.
- Active queue check, staging only: dispatch a no-op job to a dedicated queue, run one worker (`php artisan queue:work --once --queue=healthcheck`), confirm the expected side effect (log line, health row, metric). Never on production.

## Spring Boot

```bash
mvn -T 4 clean verify -DskipTests             # or ./gradlew clean assemble -x test
mvn -T 4 spotbugs:check pmd:check checkstyle:check
mvn -T 4 test && mvn jacoco:report            # or ./gradlew test jacocoTestReport
mvn org.owasp:dependency-check-maven:check    # or ./gradlew dependencyCheckAnalyze
```

Production-code greps:

```bash
grep -rn "System\.out\.print" src/main/ --include="*.java"      # use a logger
grep -rn "e\.getMessage()" src/main/ --include="*.java"          # raw exception text in responses
grep -rn "allowedOrigins.*\*" src/main/ --include="*.java"       # wildcard CORS
```

Report shape:

```text
Build:     PASS | FAIL
Static:    PASS | FAIL (spotbugs/pmd/checkstyle)
Tests:     PASS | FAIL (X/Y passed, Z% coverage)
Security:  PASS | FAIL (CVE findings: N)
Diff:      N files changed
Overall:   READY | NOT READY
```

In a long session, rerun the short loop (tests plus one static analyzer) after each significant change or every 30-60 minutes.

## Quarkus

```bash
mvn clean verify -DskipTests
mvn checkstyle:check pmd:check spotbugs:check
mvn test jacoco:report jacoco:check           # enforces the configured threshold
mvn org.owasp:dependency-check-maven:check
mvn quarkus:audit                             # if the plugin version supports it
mvn package -Dnative -Dquarkus.native.container-build=true
```

Smoke-test the native binary or container locally:

```bash
curl -fsS http://localhost:8080/q/health/live
curl -fsS http://localhost:8080/q/health/ready
```

- Native startup under 100 ms and memory footprint acceptable for the target.
- Readiness must fail when a critical dependency (database) is down; liveness must not.
- Container image scan with a local tool (`trivy image`, `grype`) if installed.
- A hosted quality server or coverage-upload service is optional and needs its own token; the audit does not depend on either.
