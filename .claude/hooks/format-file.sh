#!/usr/bin/env bash
# PostToolUse hook (Edit, Write): formats the file Claude just changed, with the formatter of its part of the project
# (the same ones as `just fmt`). Silent and never blocking: a file that cannot be formatted (syntax error, tool
# missing) is left as it is, and `just check` reports it.
#
# Input: the tool call as JSON on stdin.
set -uo pipefail

file=$(jq -r '.tool_input.file_path // empty')
root=${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null)}
[[ -z "$file" || -z "$root" || ! -f "$file" ]] && exit 0
relative=${file#"$root"/}

case "$relative" in
  backend/src/*.kt)
    (cd "$root/backend" && ./gradlew spotlessApply -PspotlessIdeHook="$file" --console=plain -q) >/dev/null 2>&1 ;;
  simulator/src/simulator/generated/*) ;;
  simulator/*.py | e2e/*.py)
    project=${relative%%/*}
    uv run --directory "$root/$project" ruff format -q "$file" >/dev/null 2>&1 ;;
  web/src/*.ts | web/src/*.html | web/src/*.css)
    "$root/web/node_modules/.bin/prettier" --write --log-level silent "$file" >/dev/null 2>&1 ;;
esac
exit 0
