"""Count one reconciled state per baseline requirement, offline and without persistence."""
import json
import sys

STATES = ("accepted", "conditional", "partial", "research", "untouched")


def next_check(check):
    """Reconcile an optional current check. No execution, permission or budget decisions."""
    if not isinstance(check, dict) or check.get("stage") not in {"setup", "plan", "research", "development"}:
        raise ValueError
    flags = {"cancelled", "blocked", "stalled", "new_remedy", "retried", "candidate", "answered"}
    if (check.keys() - flags - {"stage"} or
            any(type(check[k]) is not bool for k in flags.intersection(check))):
        raise ValueError
    if check.get("cancelled"):
        return "stop"
    if check["stage"] != "development":
        return "stay_in_scope"
    if check.get("blocked"):
        return "checkpoint"
    if check.get("stalled"):
        return "one_correction" if check.get("new_remedy") and not check.get("retried") else "checkpoint"
    if check.get("candidate"):
        return "finish_candidate_checks"
    return "implement" if check.get("answered") else "resolve_prerequisite"


def count_coverage(data):
    if not isinstance(data, dict):
        raise ValueError
    ids, states = data.get("ids"), data.get("states")
    if (not isinstance(ids, list) or not ids or not all(isinstance(i, str) and i.strip() == i and i for i in ids)
            or len(set(ids)) != len(ids) or not isinstance(states, dict) or not states.keys() <= set(ids)
            or any(value not in STATES for value in states.values())):
        raise ValueError
    result = dict.fromkeys(STATES, 0)
    for item in ids:
        result[states.get(item, "untouched")] += 1
    if "check" in data:
        result["next_check"] = next_check(data["check"])
    return dict(total=len(ids), **result)


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


if __name__ == "__main__":
    try:
        print(json.dumps(count_coverage(json.load(sys.stdin, object_pairs_hook=unique))))
    except (ValueError, TypeError, RecursionError):
        sys.exit("Invalid baseline, duplicate requirement or conflicting state")
