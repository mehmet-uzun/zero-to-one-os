#!/usr/bin/env bash
# scripts/setup.sh: one-command, idempotent local setup for this repository.
#
# Copy to scripts/setup.sh, delete the ecosystems you do not use, and point
# README "Quick start" and the devcontainer postCreateCommand at it.
#
#   scripts/setup.sh              # install, create .env if missing, verify
#   scripts/setup.sh --dry-run    # print every action, change nothing
#   scripts/setup.sh --services   # also start local services from the compose file
#   scripts/setup.sh --no-verify  # skip the final check run
#
# Safe to re-run: every step checks before it acts. Never uses sudo, never
# overwrites .env, never prints values from .env (only variable names).
set -euo pipefail

DRY_RUN=0
SERVICES=0
VERIFY=1
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    --services) SERVICES=1 ;;
    --no-verify) VERIFY=0 ;;
    -h|--help) sed -n '2,13p' "$0"; exit 0 ;;
    *) echo "unknown argument: $arg" >&2; exit 2 ;;
  esac
done

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

say()  { printf '==> %s\n' "$*"; }
warn() { printf 'WARN: %s\n' "$*" >&2; }
die()  { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
run()  {
  if [ "$DRY_RUN" -eq 1 ]; then printf '[dry-run] %s\n' "$*"; else "$@"; fi
}
need() {  # need <command> <how to install>
  command -v "$1" >/dev/null 2>&1 || die "$1 not found. Install: $2"
}

# 1. Prerequisites: fail early with the install hint, never install system packages here.
need git "your OS package manager"
[ -f package.json ]   && need node "a version manager (mise, fnm, nvm) using .nvmrc"
[ -f pyproject.toml ] && need uv   "your package manager or the official uv installer (download, inspect, then run)"
[ -f Cargo.toml ]     && need cargo "rustup; rust-toolchain.toml selects the version"
[ -f go.mod ]         && need go   "the official Go distribution or a version manager"

# 2. Runtime versions: compare with the repo's pins (read-only helper).
if [ -f scripts/env_check.py ] && command -v python3 >/dev/null 2>&1; then
  say "checking pinned versions"
  python3 scripts/env_check.py . || warn "version mismatches above; fix them before trusting test results"
fi

# 3. Dependencies, exactly as locked. A changed lockfile after this step is a bug.
if [ -f package.json ]; then
  if   [ -f pnpm-lock.yaml ]; then need pnpm "corepack enable (pins from packageManager)"; run pnpm install --frozen-lockfile
  elif [ -f yarn.lock ];      then need yarn "corepack enable (pins from packageManager)"; run yarn install --immutable
  elif [ -f bun.lock ] || [ -f bun.lockb ]; then need bun "the official Bun installer"; run bun install --frozen-lockfile
  elif [ -f package-lock.json ]; then run npm ci
  else warn "package.json without a lockfile: run your package manager's install once and commit the lockfile"
  fi
fi
[ -f pyproject.toml ] && [ -f uv.lock ] && run uv sync --locked
[ -f Cargo.toml ] && run cargo fetch --locked
[ -f go.mod ] && run go mod download

# 4. Environment file: create from the example once; report missing names, never values.
env_keys() { sed -E 's/^[[:space:]]*export[[:space:]]+//' "$1" | grep -E '^[A-Za-z_][A-Za-z0-9_]*=' | cut -d= -f1 | sort -u; }
if [ -f .env.example ]; then
  if [ ! -f .env ]; then
    say "creating .env from .env.example (fill in local values)"
    run cp .env.example .env
  elif [ "$DRY_RUN" -eq 0 ]; then
    missing="$(comm -23 <(env_keys .env.example) <(env_keys .env) || true)"
    [ -n "$missing" ] && warn "variables in .env.example missing from .env: $(echo "$missing" | tr '\n' ' ')"
  fi
  if git rev-parse --git-dir >/dev/null 2>&1 && ! git check-ignore -q .env; then
    die ".env is not git-ignored; add it to .gitignore before continuing"
  fi
fi

# 5. Git hooks, if the repo defines them.
if [ -f lefthook.yml ] || [ -f .lefthook.yml ]; then
  if command -v lefthook >/dev/null 2>&1; then run lefthook install; else warn "lefthook not installed; hooks skipped"; fi
elif [ -f .pre-commit-config.yaml ]; then
  if command -v pre-commit >/dev/null 2>&1; then run pre-commit install; else warn "pre-commit not installed; hooks skipped"; fi
fi

# 6. Local services (opt-in): loopback-bound ports, wait for health.
if [ "$SERVICES" -eq 1 ]; then
  compose_file=""
  for f in compose.yaml compose.yml docker-compose.yml docker-compose.yaml; do
    [ -f "$f" ] && compose_file="$f" && break
  done
  [ -n "$compose_file" ] || die "--services given but no compose file found"
  need docker "Docker Desktop, OrbStack, Colima or Docker Engine"
  run docker compose -f "$compose_file" up -d --wait
  # Project-specific follow-ups, for example:
  # run make migrate
  # run make seed
fi

# 7. Verify: the same command CI runs.
if [ "$VERIFY" -eq 1 ]; then
  if [ -f Makefile ] && grep -qE '^check:' Makefile; then run make check
  elif [ -f package.json ] && grep -q '"check"' package.json; then run npm run check
  else warn "no 'check' entry point; run the test suite by hand"
  fi
fi

say "setup complete"
