#!/usr/bin/env bash
#
# Demo script for workflow-agent.
# Runs a full agent workflow with pauses for readability.
# Use with: asciinema rec demo.cast -c "bash demo/run-demo.sh"
#

set -e

# Keep the demo self-contained. Never delete the developer's real memory.
DEMO_DIR="$(mktemp -d "${TMPDIR:-/tmp}/workflow-agent-demo.XXXXXX")"
trap 'rm -rf "$DEMO_DIR"' EXIT
export WORKFLOW_AGENT_DB_PATH="$DEMO_DIR/memory.db"
export WORKFLOW_AGENT_DIGEST_DIR="$DEMO_DIR/digest"

# Helper: print a command, then run it, with a pause before.
run_step() {
    local cmd="$1"
    sleep 2
    echo "\$ $cmd"
    sleep 1
    eval "$cmd"
    echo
}

# Clear the screen for a clean start.
clear
sleep 2

# Run the agent.
run_step "uv run run_agent.py \"Find new papers on 'mcp' and 'prompt injection'. Save a digest.\""

# Show the digest written by this demo run.
run_step "cat \"$DEMO_DIR/digest/\"*.md"

# Final pause so viewers can read the output.
sleep 3
