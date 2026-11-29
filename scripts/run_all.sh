#!/usr/bin/env bash
# Final evaluation: every scenario with the three policies (+ stateless for recall).
# Existing traces are skipped, so the script can be interrupted and restarted.
cd "$(dirname "$0")/.." || exit 1
mkdir -p logs/final

if [ ! -f logs/final/RUN_INFO.txt ]; then
  {
    echo "date: $(date -Iseconds)"
    echo "commit: $(git rev-parse --short HEAD)"
    echo "tags: $(git tag --points-at HEAD | tr '\n' ' ')"
    grep -E '^(name|num_ctx|num_predict|temperature|seed|think|recent_turns)' config.toml
    ollama list
  } > logs/final/RUN_INFO.txt
fi

SCENARIOS="recall context_growth persistent_constraint state_invalidation state_replacement trip_budget_update recipe_diet_cancel quick_dinner_temporary code_language_nuance charity_run_fact long_constraint"
POLICIES="full_history recent_window managed"
failed=""

run() {
  scenario=$1
  policy=$2
  out="logs/final/$(echo "$scenario" | tr _ -)-$(echo "$policy" | tr _ -).json"
  [ -f "$out" ] && return
  echo "== $scenario / $policy ($(date +%H:%M:%S))"
  if uv run python -m assistant.evaluation.run "scenarios/$scenario.yaml" \
      --policy "$policy" --output "$out.part"; then
    mv "$out.part" "$out"
  else
    rm -f "$out.part"
    failed="$failed $scenario/$policy"
  fi
}

run recall stateless
for s in $SCENARIOS; do
  for p in $POLICIES; do
    run "$s" "$p"
  done
done

echo
echo "Termine. Echecs :${failed:- aucun}"
