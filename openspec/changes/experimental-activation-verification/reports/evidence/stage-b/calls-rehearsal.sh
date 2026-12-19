#!/usr/bin/env bash
# Call counter for the DISPOSABLE stack (rehearsal): prints one integer, the model calls recorded so far (all time).
# The rehearsal uses the substitute model, so it counts both backends; the counter for the owner's stack counts only 'gemini'.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
bash "$HERE/../stack.sh" sql "select coalesce(sum(coalesce(attempts,1)),0) from llm_usage_events where backend in ('gemini','fake')" | tail -1
