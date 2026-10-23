#!/usr/bin/env bash
# Find which test file creates an unwanted file or directory.
# Runs test files one at a time and stops at the first one that creates the target.
# Adapted from systematic-debugging (https://github.com/nkchivas/openclaw-skill-systematic-debugging, MIT).
#
# Usage:   bash find-polluter.sh <path_to_check> <test_file_glob>
# Example: bash find-polluter.sh '.git' './src/*.test.ts'
#          TEST_CMD="pnpm vitest run" bash find-polluter.sh 'tmp/leak.db' './test/*.spec.ts'
#
# TEST_CMD defaults to "npm test". The test file path is appended to it.
# Exit codes: 0 = no polluter found, 1 = polluter found or bad usage.

set -euo pipefail

if [ $# -ne 2 ]; then
  echo "Usage: $0 <path_to_check> <test_file_glob>" >&2
  echo "Example: $0 '.git' './src/*.test.ts'" >&2
  exit 1
fi

POLLUTION_CHECK="$1"
TEST_PATTERN="$2"
TEST_CMD="${TEST_CMD:-npm test}"

if [ -e "$POLLUTION_CHECK" ]; then
  echo "Error: $POLLUTION_CHECK already exists. Delete it before you run this script." >&2
  exit 1
fi

TEST_FILES=$(find . -path "$TEST_PATTERN" -not -path '*/node_modules/*' | sort)
if [ -z "$TEST_FILES" ]; then
  echo "Error: no files match $TEST_PATTERN. Use a find -path pattern, for example './src/*.test.ts'." >&2
  exit 1
fi
TOTAL=$(echo "$TEST_FILES" | wc -l | tr -d ' ')

echo "Looking for the test that creates: $POLLUTION_CHECK"
echo "Test command: $TEST_CMD <file>"
echo "Found $TOTAL test files"

COUNT=0
for TEST_FILE in $TEST_FILES; do
  COUNT=$((COUNT + 1))
  echo "[$COUNT/$TOTAL] $TEST_FILE"
  $TEST_CMD "$TEST_FILE" > /dev/null 2>&1 || true

  if [ -e "$POLLUTION_CHECK" ]; then
    echo
    echo "FOUND POLLUTER: $TEST_FILE"
    echo "Created: $POLLUTION_CHECK"
    ls -la "$POLLUTION_CHECK"
    echo "Next: $TEST_CMD $TEST_FILE"
    exit 1
  fi
done

echo
echo "No polluter found."
exit 0
