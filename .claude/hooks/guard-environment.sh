#!/usr/bin/env bash
# PreToolUse hook (Bash): asks the user to confirm commands that start, stop or wipe the local environment,
# or that rewrite what is published. The environment is often already running in the user's own terminal
# (`just up`): stopping it, or wiping its volumes, destroys their session.
#
# Input: the tool call as JSON on stdin. Output: a permission decision "ask" with its reason, or nothing.
set -euo pipefail

command=$(jq -r '.tool_input.command // empty')
[[ -z "$command" ]] && exit 0

# A command at the start of the line or after ; & | ( — not a quoted argument such as grep "just down".
at_command_start='(^|[;&|(][[:space:]]*)'

ask() {
  jq -n --arg reason "$1" '{
    hookSpecificOutput: {
      hookEventName: "PreToolUse",
      permissionDecision: "ask",
      permissionDecisionReason: $reason
    }
  }'
  exit 0
}

if grep -qE "${at_command_start}(docker[[:space:]]+compose[^;&|]*[[:space:]](-v|--volumes)([[:space:]]|$)|docker[[:space:]]+volume[[:space:]]+(rm|prune)|docker[[:space:]]+system[[:space:]]+prune)" <<<"$command"; then
  ask "Deletes Docker volumes: the PostgreSQL data of the environment is lost. Confirm only if the user asked for it."
fi

if grep -qE "${at_command_start}(just[[:space:]]+(up|down)|process-compose([[:space:]]+[^;&|]*)?[[:space:]](up|down)|process-compose[[:space:]]+process[[:space:]]+(stop|restart|start)|docker[[:space:]]+compose[[:space:]]+([^;&|]*[[:space:]])?(up|down|stop|restart|rm|kill)|colima[[:space:]]+(stop|delete|restart))([[:space:]]|$)" <<<"$command"; then
  ask "Starts or stops the local environment, which may already run in the user's terminal (just up). Check first (pgrep -f 'process-compose up', ports 8080/9092/5432) and confirm with the user."
fi

if grep -qE "${at_command_start}(git[[:space:]]+push[^;&|]*[[:space:]](-f|--force|--force-with-lease|--delete|--mirror)|gh[[:space:]]+repo[[:space:]]+(edit|delete|rename|archive))([[:space:]=]|$)" <<<"$command"; then
  ask "Rewrites or deletes what is published on GitHub. Confirm with the user."
fi

exit 0
