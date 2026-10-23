#!/usr/bin/env bash
# One command from clone to a working, verifiable local environment.
# Safe to run again at any time: every step skips work that is already done.
#
# Usage:
#   bash init.sh           set up, check the app answers, and keep it running until stopped
#   bash init.sh --smoke   set up, check the app answers, then stop it and exit (CI, verification)
#
# Each failure prints what broke and what to try. Server output goes to .init/dev-server.log.
#
# Extend it: add a project step in the "Project setup" block below (fixtures, a queue, a fake
# mail server). Every step must be safe to run twice. Keep AGENTS.md in step with what it starts.
#
# A workspace that runs several repos together sets these in the environment:
#   DEV_SERVER_PORT=<port>   serve on this port instead of the default below
#   SKIP_SERVICES=1          do not start the compose services; the workspace started them
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

SERVE=true
[[ "${1:-}" == "--smoke" ]] && SERVE=false

# ── Config ──────────────────────────────────────────────────
# Set a value to "" to skip that step.

PACKAGE_MANAGER="{{PACKAGE_MANAGER}}"   # npm | pnpm | yarn | pip | uv | poetry | go | cargo | mvn | gradle | none
COMPOSE_FILE="{{COMPOSE_FILE}}"         # local services: database, cache, fake auth server
MIGRATE_CMD="{{MIGRATE_CMD}}"
SEED_CMD="{{SEED_CMD}}"                 # must be idempotent
CODEGEN_CMD="{{CODEGEN_CMD}}"
E2E_SETUP_CMD="{{E2E_SETUP_CMD}}"       # what the end-to-end layer needs, e.g. "pnpm exec playwright install chromium"
DEV_SERVER_CMD="{{DEV_SERVER_CMD}}"
DEV_SERVER_PORT="${DEV_SERVER_PORT:-{{DEV_SERVER_PORT}}}"
HEALTH_ENDPOINT="{{HEALTH_ENDPOINT}}"   # path that returns 2xx or 3xx when the app is ready
STARTUP_TIMEOUT="${STARTUP_TIMEOUT:-120}"  # seconds; first compiles can be slow

# ── Helpers ─────────────────────────────────────────────────

LOG_DIR=".init"
SERVER_LOG="$LOG_DIR/dev-server.log"

step() { printf '\n── %s ──\n' "$1"; }
ok()   { printf '  ✓ %s\n' "$1"; }
skip() { printf '  - %s\n' "$1"; }
fail() { printf '  ✗ %s\n' "$1" >&2; [[ -n "${2:-}" ]] && printf '    fix: %s\n' "$2" >&2; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || fail "$1 not found on PATH" "${2:-install $1}"; }
run()  { local label="$1"; shift; if bash -c "$*"; then ok "$label"; else fail "$label failed: $*" "${FIX:-read the output above}"; fi; }

port_open() { (: > "/dev/tcp/localhost/$1") 2>/dev/null; }  # bash /dev/tcp, so nc is not needed

cleanup() {
  if [[ -n "${SERVER_PID:-}" ]]; then
    # Kill the whole process group: dev-server wrappers (pnpm, uvicorn --reload)
    # spawn children that keep the port after the parent alone is killed.
    kill -- -"$SERVER_PID" 2>/dev/null || kill "$SERVER_PID" 2>/dev/null || true
    wait "$SERVER_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT

# ── 1. Environment file ─────────────────────────────────────

step "Environment"
ENV_FILE=".env"
ENV_TEMPLATE="$ENV_FILE.example"
if [[ -f "$ENV_FILE" ]]; then
  skip "$ENV_FILE exists"
elif [[ -f "$ENV_TEMPLATE" ]]; then
  cp "$ENV_TEMPLATE" "$ENV_FILE" && ok "created $ENV_FILE from $ENV_TEMPLATE"
else
  skip "no $ENV_TEMPLATE"
fi

# ── 2. Dependencies ─────────────────────────────────────────

step "Dependencies"
case "$PACKAGE_MANAGER" in
  npm)    need npm "install Node.js";  run "npm install"  npm install ;;
  pnpm)   need pnpm "corepack enable"; run "pnpm install" pnpm install ;;
  yarn)   need yarn "corepack enable"; run "yarn install" yarn install ;;
  pip)    need pip;    run "pip install"    pip install -r requirements.txt ;;
  uv)     need uv;     run "uv sync"        uv sync ;;
  poetry) need poetry; run "poetry install" poetry install ;;
  go)     need go;     run "go mod download" go mod download ;;
  cargo)  need cargo;  run "cargo fetch"    cargo fetch ;;
  mvn)    need mvn;    run "mvn dependency:resolve" mvn -q dependency:resolve ;;
  gradle) run "gradle dependencies" ./gradlew -q dependencies ;;
  none|"") skip "no package manager" ;;
  *)      fail "unknown PACKAGE_MANAGER: $PACKAGE_MANAGER" "set it at the top of init.sh" ;;
esac

if [[ -n "$E2E_SETUP_CMD" ]]; then
  run "end-to-end test setup" "$E2E_SETUP_CMD"
fi

# ── 3. Local services ───────────────────────────────────────

step "Local services"
if [[ -n "${SKIP_SERVICES:-}" ]]; then
  skip "SKIP_SERVICES is set: the caller started the services"
elif [[ -n "$COMPOSE_FILE" ]] && [[ -f "$COMPOSE_FILE" ]]; then
  need docker "install Docker Desktop, colima, or OrbStack"
  docker info >/dev/null 2>&1 || fail "docker daemon is not running" "start Docker (or: colima start)"
  # --wait blocks until each service is running, and healthy if it has a healthcheck.
  FIX="docker compose -f $COMPOSE_FILE logs" \
    run "docker compose up (waited for healthy)" "docker compose -f '$COMPOSE_FILE' up -d --wait"
else
  skip "no compose file"
fi

# ── 4. Database and code generation ─────────────────────────

step "Database"
if [[ -n "$CODEGEN_CMD" ]]; then run "codegen: $CODEGEN_CMD" "$CODEGEN_CMD"; else skip "no codegen"; fi
if [[ -n "$MIGRATE_CMD" ]]; then
  # A database without a compose healthcheck can be running but not yet accepting
  # connections, so retry before calling it a failure.
  for i in $(seq 10); do bash -c "$MIGRATE_CMD" && break; [[ "$i" -eq 10 ]] && \
    fail "migrate failed: $MIGRATE_CMD" "check DATABASE_URL in $ENV_FILE and that the database is up"; sleep 3; done
  ok "migrate: $MIGRATE_CMD"
else
  skip "no migrations"
fi
if [[ -n "$SEED_CMD" ]]; then run "seed: $SEED_CMD" "$SEED_CMD"; else skip "no seed"; fi

# ── Project setup ───────────────────────────────────────────
# Add steps here that the app needs before it starts, each safe to run twice. Example:
#   run "fixtures: sample files" "cp -n fixtures/*.csv data/"

step "Project setup"
skip "none"

# ── 5. App ──────────────────────────────────────────────────

step "App"
if [[ -z "$DEV_SERVER_CMD" ]]; then
  skip "no dev server (library or CLI)"
else
  if [[ -n "$DEV_SERVER_PORT" ]] && port_open "$DEV_SERVER_PORT"; then
    fail "port $DEV_SERVER_PORT is already in use, so the app cannot start" \
      "stop the old server (lsof -ti tcp:$DEV_SERVER_PORT | xargs kill) and run init.sh again"
  fi

  mkdir -p "$LOG_DIR"
  # set -m gives the server its own process group, so cleanup can kill all of it.
  set -m
  bash -c "$DEV_SERVER_CMD" >"$SERVER_LOG" 2>&1 &
  SERVER_PID=$!
  set +m
  ok "started (pid $SERVER_PID): $DEV_SERVER_CMD. Log: $SERVER_LOG"

  if [[ -n "$DEV_SERVER_PORT" ]]; then
    url="http://localhost:${DEV_SERVER_PORT}${HEALTH_ENDPOINT}"
    ready=false
    for _ in $(seq "$STARTUP_TIMEOUT"); do
      kill -0 "$SERVER_PID" 2>/dev/null || break
      if [[ -n "$HEALTH_ENDPOINT" ]]; then
        status=$(curl -s -o /dev/null -w '%{http_code}' "$url" 2>/dev/null || true)
        [[ "$status" =~ ^[23] ]] && { ready=true; break; }
      elif port_open "$DEV_SERVER_PORT"; then
        ready=true; break
      fi
      sleep 1
    done
    if [[ "$ready" != true ]]; then
      echo "  last lines of $SERVER_LOG:" >&2
      tail -n 20 "$SERVER_LOG" >&2 || true
      fail "app did not answer at $url within ${STARTUP_TIMEOUT}s" \
        "read $SERVER_LOG; raise STARTUP_TIMEOUT if the first compile is slow"
    fi
    ok "app answers at $url"
  fi
fi

# ── Done ────────────────────────────────────────────────────

step "Ready"
ok "local environment is up"

if [[ "$SERVE" == true ]] && [[ -n "${SERVER_PID:-}" ]]; then
  ok "Serving on port ${DEV_SERVER_PORT:-?}. Stop this script to stop the app."
  wait "$SERVER_PID"
fi
