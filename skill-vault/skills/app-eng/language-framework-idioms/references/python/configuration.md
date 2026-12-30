# Python configuration

Externalise everything that differs between environments, parse it once into a typed object at start-up, and crash immediately with a readable message when something required is missing.

## Rules

1. Environment-specific values (URLs, credentials, feature flags, limits) come from environment variables or mounted secret files, never from code.
2. One typed settings class; the rest of the code receives that object (import the singleton or inject it). No `os.getenv` scattered through modules.
3. Validate at boot. Missing or malformed values stop the process with a list of what is wrong.
4. Local-development defaults are fine for hosts and ports; secrets never get a default.
5. Prefix related variables (`DB_HOST`, `DB_PORT`, `REDIS_URL`, `AUTH_TOKEN_TTL_SECONDS`) so `env | grep DB_` is useful.
6. Document every variable in the README or a committed `.env.example` with placeholder values; the real `.env` is git-ignored.

## Typed settings with pydantic-settings

```python
import sys
from pydantic import Field, ValidationError, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8",
                                      secrets_dir="/run/secrets")

    db_host: str = Field(default="localhost", alias="DB_HOST")
    db_port: int = Field(default=5432, alias="DB_PORT")
    db_password: str = Field(alias="DB_PASSWORD")          # required, no default
    allowed_hosts: list[str] = Field(default_factory=list, alias="ALLOWED_HOSTS")
    debug: bool = Field(default=False, alias="DEBUG")

    @model_validator(mode="after")
    def check_consistency(self) -> "Settings":
        if self.debug and "*" in self.allowed_hosts:
            raise ValueError("DEBUG with ALLOWED_HOSTS='*' is not allowed")
        return self


def load_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as exc:
        lines = [f"  - {'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()]
        sys.exit("Configuration error:\n" + "\n".join(lines))
```

- `secrets_dir` lets container-mounted files (`/run/secrets/db_password`) fill fields when the variable is not set.
- Booleans accept `true/false/1/0/yes/no`; integers are coerced; a comma-separated list needs a `field_validator(mode="before")` that splits the string, or JSON syntax in the variable.
- Nested groups: `env_nested_delimiter="__"` with sub-models gives `DATABASE__HOST`, `DATABASE__PORT`.
- Environment switch: an `Environment` enum field (`local`, `staging`, `production`) plus computed properties (`is_production`) instead of string comparisons spread through the code.

## Access pattern

- Scripts and workers: `settings = load_settings()` in the entry point, passed down.
- FastAPI: a cached provider overridable in tests.

  ```python
  from functools import lru_cache

  @lru_cache
  def get_settings() -> Settings:
      return load_settings()

  # in tests: app.dependency_overrides[get_settings] = lambda: Settings(DB_PASSWORD="x")
  ```

- Django uses its own settings modules; see [django.md](django.md) for the split-settings layout.

## Pitfalls

- A default for a secret ("changeme") silently reaching production.
- Reading configuration lazily on first request, so a typo surfaces hours after deploy.
- Logging the settings object: mask secret fields (`SecretStr`) before printing.
- Different names for the same value across services; agree on the prefix scheme.
