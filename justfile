# Project commands. `just` alone lists them.

set shell := ["bash", "-euo", "pipefail", "-c"]

# The backend needs JDK 25: the JAVA_HOME of the shell wins, otherwise the Homebrew openjdk@25 path.
# Keep this default in sync with process-compose.yaml.
export JAVA_HOME := env("JAVA_HOME", "/opt/homebrew/opt/openjdk@25/libexec/openjdk.jdk/Contents/Home")

# List the commands
[private]
default:
    @just --list

# Open the process-compose TUI and start infrastructure, backend, simulator and web
up:
    process-compose up --sort namespace

# Stop the applications and the infrastructure (data volumes are kept)
down:
    -process-compose down
    docker compose down

# Open Kafka UI in the browser
kafka:
    open http://localhost:8081

# Follow a topic live (from its end; extra arguments go to kcat, e.g. `just tail tracking.positions -c 5`)
tail topic="tracking.positions" *kcat_args:
    kcat -b localhost:9092 -X broker.address.family=v4 -C -t {{ topic }} -o end -u -q -f '%s\n' {{ kcat_args }} | jq --unbuffered -R 'fromjson? // .'

# Run all the tests: backend (with Testcontainers), simulator, web; formatting included
test:
    cd backend && ./gradlew check --console=plain
    cd simulator && uv run ruff format --check -q . && uv run ruff check -q . && uv run pytest
    cd e2e && uv run ruff format --check -q . && uv run ruff check -q .
    cd web && npm run -s format:check
    cd web && npm test -- --watch=false

# Quick check after a change: formatting, then the tests that need no Docker (backend domain, application, ArchUnit, contracts; simulator; web)
check:
    cd backend && ./gradlew spotlessCheck test --console=plain -q --tests '*.domain.*' --tests '*.application.*' --tests '*ArchitectureTest' --tests '*ContractTest'
    cd simulator && uv run ruff format --check -q . && uv run ruff check -q . && uv run pytest -q
    cd e2e && uv run ruff format --check -q . && uv run ruff check -q .
    cd web && npm run -s format:check && npm test -- --watch=false

# Format all the code: Kotlin (ktlint), Python (ruff), web (prettier)
fmt:
    cd backend && ./gradlew spotlessApply --console=plain -q
    cd simulator && uv run ruff format -q . && uv run ruff check --fix -q .
    cd e2e && uv run ruff format -q . && uv run ruff check --fix -q .
    cd web && npm run -s format

# Delete the trucks left by the end-to-end tests (e2e-…) from the running database; reload the map afterwards
clean-e2e:
    docker compose exec -T postgres psql -U fleet -d fleet -c "delete from tracking.truck_position where truck_id like 'e2e-%'"

# Check that the tools needed to run the project are installed
doctor:
    #!/usr/bin/env bash
    set -uo pipefail
    failures=0
    ok()   { printf '  \033[32m✔\033[0m %s\n' "$1"; }
    fail() { printf '  \033[31m✘\033[0m %s\n      → %s\n' "$1" "$2"; failures=$((failures + 1)); }
    has()  { command -v "$1" >/dev/null 2>&1; }
    echo "Tools"
    for tool in docker just process-compose kcat jq uv npm; do
      if has "$tool"; then ok "$tool"; else fail "$tool missing" "see the README, « Démarrage rapide »"; fi
    done
    echo "Versions"
    if [[ -x "$JAVA_HOME/bin/java" ]] && "$JAVA_HOME/bin/java" -version 2>&1 | grep -qE 'version "25'; then
      ok "JDK 25 ($JAVA_HOME)"
    else
      fail "JDK 25 not found at JAVA_HOME=$JAVA_HOME" "brew install openjdk@25, or export JAVA_HOME to a JDK 25"
    fi
    node_major=$(node --version 2>/dev/null | sed -E 's/^v([0-9]+).*/\1/')
    if [[ "${node_major:-0}" -ge 24 ]]; then ok "Node.js $(node --version)"; else fail "Node.js 24 or later missing" "install Node.js 24 (nodejs.org, nvm or brew install node@24)"; fi
    if has uv && uv python find 3.15 >/dev/null 2>&1; then ok "Python 3.15 (uv)"; else fail "Python 3.15 missing" "uv python install 3.15 (uv also installs it on first run)"; fi
    echo "Docker"
    if docker info >/dev/null 2>&1; then ok "Docker daemon running"; else fail "Docker daemon not reachable" "colima start (or start Docker Desktop)"; fi
    echo "Ports"
    if pgrep -f "process-compose up" >/dev/null; then
      ok "environment already running (just up): ports in use by it"
    else
      for port in 4200 5432 8080 8081 8090 9092; do
        if lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then fail "port $port already in use" "lsof -nP -iTCP:$port -sTCP:LISTEN to see by what"; else ok "port $port free"; fi
      done
    fi
    if [[ $failures -eq 0 ]]; then echo "Ready: just up"; else echo "$failures problem(s) to fix"; exit 1; fi

# Run the end-to-end tests against the running environment (`just up`); extra arguments go to pytest
e2e *pytest_args:
    cd e2e && uv run pytest {{ pytest_args }}

# Regenerate the Python (simulator) and Kotlin (backend) code from contracts/
contracts:
    cd simulator && uv run datamodel-codegen
    cd backend && ./gradlew generate --console=plain

# Fetch the road routes between neighbour cities from the public OSRM demo server (1 request/s, ~4 min), into simulator/src/simulator/data/routes.json (to commit)
routes:
    cd simulator && uv run python -m simulator.osrm
