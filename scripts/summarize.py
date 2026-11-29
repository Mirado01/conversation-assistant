import json
import os

LOGS = "logs"
SCENARIOS = [
    "recall", "state-replacement", "state-invalidation",
    "persistent-constraint", "context-growth", "long-constraint",
]
POLICIES = [
    "stateless", "recent-window", "full-history",
    "managed-v2", "managed-v3", "managed-v4",
]


def load(scenario, policy):
    path = os.path.join(LOGS, f"{scenario}-{policy}.json")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)["records"]


def maintenance_tokens(record):
    calls = record["maintenance_calls"]
    return (calls["prompt_eval_count"] or 0) + (calls["eval_count"] or 0)


def main():
    lines = [
        "| Scénario | Stratégie | Tours | Prompts | Maintenance | Appels | Total | Faits finaux |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for scenario in SCENARIOS:
        for policy in POLICIES:
            records = load(scenario, policy)
            if records is None:
                continue
            prompt = sum(r["prompt_eval_count"] or 0 for r in records)
            maint = sum(maintenance_tokens(r) for r in records)
            calls = sum(r["maintenance_calls"]["call_count"] for r in records)
            facts = records[-1]["manager_state_after"].get("facts")
            nfacts = "-" if facts is None else len(facts)
            lines.append(
                f"| {scenario} | {policy} | {len(records)} | {prompt} | "
                f"{maint} | {calls} | {prompt + maint} | {nfacts} |"
            )

    full = load("long-constraint", "full-history")
    managed = load("long-constraint", "managed-v4")
    if full and managed and len(full) == len(managed):
        cum_full = cum_managed = 0
        flags = []
        for f, m in zip(full, managed):
            cum_full += f["prompt_eval_count"] or 0
            cum_managed += (m["prompt_eval_count"] or 0) + maintenance_tokens(m)
            flags.append(cum_managed <= cum_full)
        start = next((i for i in range(len(flags)) if all(flags[i:])), None)
        lines.append("")
        if start is None:
            lines.append(
                "long-constraint : Managed v4 ne rattrape pas Full History "
                "sur cette conversation."
            )
        else:
            lines.append(
                "long-constraint : le coût cumulé de Managed v4 devient "
                f"durablement inférieur à celui de Full History à partir du tour "
                f"{start + 1} (cumul final : Managed {cum_managed}, "
                f"Full History {cum_full})."
            )

    text = "\n".join(lines) + "\n"
    with open("results.md", "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()
