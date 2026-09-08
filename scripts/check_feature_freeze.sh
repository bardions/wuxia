#!/usr/bin/env bash
set -euo pipefail

# Closed-alpha feature-freeze policy gate.
# Goal: prevent non-alpha-critical expansion work from landing while freeze is active.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

ALLOWLIST_FILE="${ALPHA_FEATURE_FREEZE_ALLOWLIST:-.github/alpha-feature-freeze-allowlist.txt}"
TEMP_ALLOWLIST_FILE="${ALPHA_FEATURE_FREEZE_TEMP_ALLOWLIST:-.github/alpha-feature-freeze-temp-allowlist.txt}"
BLOCKLIST_FILE="${ALPHA_FEATURE_FREEZE_BLOCKLIST:-.github/alpha-feature-freeze-blocklist.txt}"
FREEZE_ENABLED="${ALPHA_FEATURE_FREEZE_ENABLED:-true}"
BYPASS_FREEZE="${ALPHA_FEATURE_FREEZE_BYPASS:-false}"

fail() {
  printf '[feature-freeze] ERROR: %s\n' "$*" >&2
  exit 1
}

info() {
  printf '[feature-freeze] %s\n' "$*"
}

load_allowlist() {
  [[ -f "$ALLOWLIST_FILE" ]] || fail "Missing allowlist file: $ALLOWLIST_FILE"

  mapfile -t RAW_PATTERNS < "$ALLOWLIST_FILE"
  ALLOW_PATTERNS=()
  for line in "${RAW_PATTERNS[@]}"; do
    # Trim leading/trailing whitespace.
    line="${line#${line%%[![:space:]]*}}"
    line="${line%${line##*[![:space:]]}}"
    [[ -z "$line" ]] && continue
    [[ "$line" == \#* ]] && continue
    ALLOW_PATTERNS+=("$line")
  done

  [[ ${#ALLOW_PATTERNS[@]} -gt 0 ]] || fail "Allowlist is empty: $ALLOWLIST_FILE"

  # Optional temporary exception list for narrowly-approved alpha work.
  if [[ -f "$TEMP_ALLOWLIST_FILE" ]]; then
    mapfile -t RAW_TEMP_PATTERNS < "$TEMP_ALLOWLIST_FILE"
    local line
    for line in "${RAW_TEMP_PATTERNS[@]}"; do
      line="${line#${line%%[![:space:]]*}}"
      line="${line%${line##*[![:space:]]}}"
      [[ -z "$line" ]] && continue
      [[ "$line" == \#* ]] && continue
      ALLOW_PATTERNS+=("$line")
    done
    info "Loaded temporary allowlist overrides from $TEMP_ALLOWLIST_FILE"
  fi
}

load_blocklist() {
  BLOCK_PATTERNS=()
  if [[ ! -f "$BLOCKLIST_FILE" ]]; then
    return 0
  fi

  mapfile -t RAW_BLOCK_PATTERNS < "$BLOCKLIST_FILE"
  local line
  for line in "${RAW_BLOCK_PATTERNS[@]}"; do
    line="${line#${line%%[![:space:]]*}}"
    line="${line%${line##*[![:space:]]}}"
    [[ -z "$line" ]] && continue
    [[ "$line" == \#* ]] && continue
    BLOCK_PATTERNS+=("$line")
  done
}

resolve_range() {
  if [[ $# -gt 0 ]]; then
    printf '%s' "$1"
    return 0
  fi

  # CI pull_request: compare against PR base SHA.
  if [[ -n "${GITHUB_BASE_REF:-}" ]] && [[ -n "${GITHUB_SHA:-}" ]]; then
    if [[ -n "${GITHUB_EVENT_PULL_REQUEST_BASE_SHA:-}" ]]; then
      printf '%s...%s' "$GITHUB_EVENT_PULL_REQUEST_BASE_SHA" "$GITHUB_SHA"
      return 0
    fi
    if git rev-parse --verify "origin/$GITHUB_BASE_REF" >/dev/null 2>&1; then
      local base
      base="$(git merge-base "origin/$GITHUB_BASE_REF" "$GITHUB_SHA")"
      printf '%s...%s' "$base" "$GITHUB_SHA"
      return 0
    fi
  fi

  # CI push: compare before->after when available.
  if [[ -n "${GITHUB_EVENT_BEFORE:-}" ]] && [[ -n "${GITHUB_SHA:-}" ]]; then
    printf '%s...%s' "$GITHUB_EVENT_BEFORE" "$GITHUB_SHA"
    return 0
  fi

  # Local fallback.
  if git rev-parse --verify HEAD~1 >/dev/null 2>&1; then
    printf '%s' 'HEAD~1...HEAD'
    return 0
  fi

  fail "Unable to determine diff range. Pass an explicit range, e.g. scripts/check_feature_freeze.sh main...HEAD"
}

collect_changed_files() {
  local range="$1"
  mapfile -t CHANGED_FILES < <(git diff --name-only --diff-filter=ACMR "$range")
}

file_is_allowed() {
  local file="$1"
  local pattern
  for pattern in "${ALLOW_PATTERNS[@]}"; do
    if [[ "$file" == $pattern ]]; then
      return 0
    fi
  done
  return 1
}

file_is_blocked() {
  local file="$1"
  local pattern
  for pattern in "${BLOCK_PATTERNS[@]:-}"; do
    if [[ "$file" == $pattern ]]; then
      return 0
    fi
  done
  return 1
}

main() {
  if [[ "$FREEZE_ENABLED" != "true" ]]; then
    info "Skipped (ALPHA_FEATURE_FREEZE_ENABLED=$FREEZE_ENABLED)"
    exit 0
  fi

  local range
  range="$(resolve_range "$@")"
  info "Checking changed files in range: $range"

  load_allowlist
  load_blocklist
  collect_changed_files "$range"

  if [[ ${#CHANGED_FILES[@]} -eq 0 ]]; then
    info "No changed files in range; PASS"
    exit 0
  fi

  local violations=()
  local blocked=()
  local f
  for f in "${CHANGED_FILES[@]}"; do
    if file_is_blocked "$f"; then
      blocked+=("$f")
      continue
    fi
    if ! file_is_allowed "$f"; then
      violations+=("$f")
    fi
  done

  if [[ ${#blocked[@]} -eq 0 ]] && [[ ${#violations[@]} -eq 0 ]]; then
    info "PASS"
    exit 0
  fi

  if [[ "$BYPASS_FREEZE" == "true" ]]; then
    if [[ ${#blocked[@]} -gt 0 ]]; then
      info "BYPASS enabled; blocklisted changes were detected:"
      printf '  - %s\n' "${blocked[@]}"
    fi
    if [[ ${#violations[@]} -gt 0 ]]; then
      info "BYPASS enabled; non-allowlisted changes were detected:"
      printf '  - %s\n' "${violations[@]}"
    fi
    info "PASS (bypassed)"
    exit 0
  fi

  if [[ ${#blocked[@]} -gt 0 ]]; then
    printf '[feature-freeze] Blocklisted files detected:\n' >&2
    printf '  - %s\n' "${blocked[@]}" >&2
    fail "Feature freeze violation. Blocklisted paths are temporarily locked for alpha stability; remove those changes or move them behind explicit exception approval."
  fi

  printf '[feature-freeze] Non-allowlisted files detected:\n' >&2
  printf '  - %s\n' "${violations[@]}" >&2
  fail "Feature freeze violation. Keep changes to allowlisted alpha-critical paths or update $ALLOWLIST_FILE with explicit review approval."
}

main "$@"
