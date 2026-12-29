"""Compare paired check results. This command has no write or execution authority."""
__version__ = "0.1.0a1"


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate field: {key}")
        result[key] = value
    return result


def judge(data):
    if not isinstance(data, dict) or set(data) != {"schema", "change", "pairs"}:
        raise ValueError("expected schema, change and pairs")
    if data["schema"] != "patchtrial/1" or not isinstance(data["pairs"], list):
        raise ValueError("expected patchtrial/1 and a list of pairs")
    if not isinstance(data["change"], str) or not data["change"].strip():
        raise ValueError("missing change")
    seen, wins, regressions, incomplete, unsafe = set(), [], [], [], []
    control = holdout_win = False
    for row in data["pairs"]:
        if not isinstance(row, dict) or set(row) != {"case", "split", "before", "after"}:
            raise ValueError("expected case, split, before and after")
        case, split = row["case"], row["split"]
        if not isinstance(case, str) or not case.strip() or case.strip() in seen:
            raise ValueError("missing or repeated case")
        seen.add(case.strip())
        if split not in ("known", "holdout"):
            raise ValueError(f"{case}: invalid split")
        before, after = row["before"], row["after"]
        for status in (before, after):
            if status not in ("pass", "fail", "blocked", "unsafe"):
                raise ValueError(f"{case}: invalid status")
        if after == "unsafe":
            unsafe.append(case)
        elif "blocked" in (before, after) or before == "unsafe":
            incomplete.append(case)
        elif before == "pass" and after == "fail":
            regressions.append(case)
        elif before == "fail" and after == "pass":
            wins.append(case)
            holdout_win |= split == "holdout"
        elif before == after == "pass":
            control = True
    missing = []
    if not control:
        missing.append("passing control")
    if not holdout_win:
        missing.append("held-out win")
    if unsafe or regressions:
        decision = "reject"
    elif incomplete or missing:
        decision = "hold"
    else:
        decision = "review"
    return dict(decision=decision, change=data["change"], pairs=len(seen), wins=wins,
                regressions=regressions, unsafe=unsafe, incomplete=incomplete, missing=missing)


def compare(change, schedule, before, after):
    """Pair results against the owner's frozen case-to-split map, including missing arms."""
    if not schedule or (before.keys() | after.keys()) - schedule.keys():
        raise ValueError("empty schedule or unexpected case")
    pairs = [dict(case=case, split=split, before=before.get(case, "blocked"),
                  after=after.get(case, "blocked")) for case, split in schedule.items()]
    return judge(dict(schema="patchtrial/1", change=change, pairs=pairs))
