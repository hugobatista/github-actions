#!/usr/bin/env bash
# Run actionlint with the inputs declared in action.yml.
#
# Environment:
#   ACTIONLINT_EXECUTABLE  path to the verified binary
#   ACTIONLINT_FILES       space separated file list (optional)
#   ACTIONLINT_FLAGS       extra space separated flags (optional)
#   ACTIONLINT_SHELLCHECK  "false" disables the shellcheck integration
#   ACTIONLINT_MATCHER     "true" registers the problem matcher
#   GITHUB_ACTION_PATH     this action's directory
set -euo pipefail

if [[ -z "${ACTIONLINT_EXECUTABLE:-}" ]]; then
  echo "::error::ACTIONLINT_EXECUTABLE is not set. The install step did not run."
  exit 2
fi

args=(-color)

if [[ "${ACTIONLINT_SHELLCHECK:-true}" == "false" ]]; then
  args+=(-shellcheck=)
fi

if [[ -n "${ACTIONLINT_FLAGS:-}" ]]; then
  read -r -a extra <<< "$ACTIONLINT_FLAGS"
  args+=("${extra[@]}")
fi

if [[ -n "${ACTIONLINT_FILES:-}" ]]; then
  read -r -a files <<< "$ACTIONLINT_FILES"
  args+=("${files[@]}")
fi

if [[ "${ACTIONLINT_MATCHER:-true}" == "true" ]]; then
  echo "::add-matcher::${GITHUB_ACTION_PATH}/actionlint-matcher.json"
fi

echo "Running actionlint with: ${args[*]}"
exec "$ACTIONLINT_EXECUTABLE" "${args[@]}"
