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
    process-compose up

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

# Run all the tests: backend, simulator, web
test:
    cd backend && ./gradlew check --console=plain
    cd simulator && uv run pytest
    cd web && npm test -- --watch=false

# Run the end-to-end tests against the running environment (`just up`); extra arguments go to pytest
e2e *pytest_args:
    cd e2e && uv run pytest {{ pytest_args }}

# Regenerate the Python (simulator) and Kotlin (backend) code from contracts/
contracts:
    cd simulator && uv run datamodel-codegen
    cd backend && ./gradlew generate --console=plain
