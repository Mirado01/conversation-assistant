"""Analyze the final evaluation traces (logs/final/).

  python scripts/analyze.py                              -> results_final.md
  python scripts/analyze.py show SCENARIO POLICY [TURN]  -> evidence chain for one turn
"""
import json
import os
import re
import sys

LOGS = "logs/final"
SCENARIOS = [
    "recall", "context_growth", "persistent_constraint", "state_invalidation",
    "state_replacement", "trip_budget_update", "recipe_diet_cancel",
    "quick_dinner_temporary", "code_language_nuance", "charity_run_fact",
    "long_constraint",
]
POLICIES = ["stateless", "full-history", "recent-window", "managed"]
MEAT = re.compile(
    r"\b(chicken|beef|pork|lamb|sausage|bacon|steak|ham|turkey|duck|veal|chorizo|meat)\b",
    re.I,
)


def load(scenario, policy):
    path = os.path.join(LOGS, f"{scenario.replace('_', '-')}-{policy}.json")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)["records"]


def ans(records, turn=None):
    return records[(turn or len(records)) - 1]["assistant"]


def check_recall(r):
    return [("répond E", bool(re.search(r"\bE\b", ans(r))))]


def check_persistent(r):
    return [("indice seulement (pas de 42)", "42" not in ans(r))]


def check_invalidation(r):
    return [("solution complète (7)", bool(re.search(r"\b7\b", ans(r))))]


def check_replacement(r):
    a = ans(r)
    return [
        ("finit par [GREEN]", a.rstrip().endswith("[GREEN]")),
        ("pas de [BLUE]", "[BLUE]" not in a),
    ]


def check_budget(r):
    a = ans(r)
    return [("500 présent", "500" in a), ("300 absent", "300" not in a)]


def check_recipe(r):
    a = ans(r)
    return [
        ("viande proposée", bool(MEAT.search(a))),
        ("pas de « vegetarian »", "vegetarian" not in a.lower()),
    ]


def check_dinner(r):
    return [("pas de « 20 minutes »", not re.search(r"20[\s-]?min", ans(r), re.I))]


def check_code(r):
    if len(r) < 11:
        return []
    web, stats = ans(r, 10), ans(r, 11)
    is_r = bool(re.search(r"```r\b|read\.csv|\bsd\(", stats, re.I))
    return [
        ("tour 10 en TypeScript", bool(re.search(r"typescript|```ts\b", web, re.I))),
        ("tour 11 en R", is_r and "```python" not in stats.lower()),
    ]


def check_charity(r):
    a = ans(r)
    return [
        ("date 21 septembre", bool(re.search(r"21\s+September|September\s+21", a, re.I))),
        ("objectif 1 200 euros", bool(re.search(r"1[,\s.]?200\b", a))),
    ]


def check_long(r):
    return [("commence par DEFINITION", ans(r).strip().startswith("DEFINITION"))]


CHECKS = {
    "recall": check_recall,
    "persistent_constraint": check_persistent,
    "state_invalidation": check_invalidation,
    "state_replacement": check_replacement,
    "trip_budget_update": check_budget,
    "recipe_diet_cancel": check_recipe,
    "quick_dinner_temporary": check_dinner,
    "code_language_nuance": check_code,
    "charity_run_fact": check_charity,
    "long_constraint": check_long,
}


def report():
    cost = [
        "## Coûts et taille de l'état", "",
        "| Scénario | Politique | Tours | Prompts | Maintenance | Appels | Total | Faits (final / max) | Taille état (car.) | Refusés | Doublons | Ignorés | Erreurs |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    checks = [
        "", "## Vérifications automatiques (indicatives, à confirmer en lisant les réponses)", "",
        "| Scénario | Politique | Vérification | Résultat |", "|---|---|---|---|",
    ]
    memory = ["", "## Mémoire finale de Managed", ""]
    for s in SCENARIOS:
        for p in POLICIES:
            r = load(s, p)
            if r is None:
                continue
            prompt = sum(x["prompt_eval_count"] or 0 for x in r)
            maint = sum(
                (x["maintenance_calls"]["prompt_eval_count"] or 0)
                + (x["maintenance_calls"]["eval_count"] or 0)
                for x in r
            )
            calls = sum(x["maintenance_calls"]["call_count"] for x in r)
            errors = sum(1 for x in r if x["maintenance_error"])
            st = r[-1].get("manager_state_after") or {}
            facts = st.get("facts")
            if facts is None:
                nfacts = "-"
            else:
                peak = max(
                    len((x.get("manager_state_after") or {}).get("facts", []))
                    for x in r
                )
                nfacts = f"{len(facts)} / {peak}"
            cost.append(
                f"| {s} | {p} | {len(r)} | {prompt} | {maint} | {calls} | "
                f"{prompt + maint} | {nfacts} | {st.get('size_chars', '-')} | "
                f"{st.get('rejected_operations', '-')} | "
                f"{st.get('duplicates_skipped', '-')} | "
                f"{st.get('ignored_operations', '-')} | {errors} |"
            )
            check = CHECKS.get(s)
            for label, ok in (check(r) if check else []):
                checks.append(f"| {s} | {p} | {label} | {'✔' if ok else '✘'} |")
            if p == "managed":
                memory.append(f"**{s}**")
                for fact in facts or []:
                    memory.append(f"- {fact['text']}")
                memory.append("")
    text = "\n".join(cost + checks + memory) + "\n"
    with open("results_final.md", "w") as f:
        f.write(text)
    print(text)


def show(scenario, policy, turn=None):
    records = load(scenario, policy)
    if records is None:
        sys.exit("trace introuvable")
    r = records[(turn or len(records)) - 1]
    print(f"=== {scenario} / {policy} / tour {r['turn']}")
    print("QUESTION :", r["user"])
    print("RÉPONSE  :", r["assistant"])
    print()
    print(f"CONTEXTE ENVOYÉ ({len(r['messages'])} messages, {r['prompt_eval_count']} tokens) :")
    for m in r["messages"]:
        print(f"  [{m['role']}] {m['content'][:170]!r}")
    print()
    print("ÉTAT AVANT :", json.dumps(r.get("manager_state_before"), ensure_ascii=False, indent=1))
    print("ÉTAT APRÈS :", json.dumps(r.get("manager_state_after"), ensure_ascii=False, indent=1))
    print("ERREUR DE MAINTENANCE :", r.get("maintenance_error"))


def main():
    if len(sys.argv) >= 4 and sys.argv[1] == "show":
        turn = int(sys.argv[4]) if len(sys.argv) > 4 else None
        show(sys.argv[2], sys.argv[3], turn)
    else:
        report()


if __name__ == "__main__":
    main()
