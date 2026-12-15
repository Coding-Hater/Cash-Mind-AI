"""Conditional Monte Carlo cash planning. Same random paths for paired scenarios."""
from datetime import timedelta
import numpy as np

from .learning import predict, SEED
from .domain import Plan

PATHS = 1500


def timing(paths, plan):
    """Find the first minimum-risk spend date on the same simulated paths."""
    if not plan.cost:
        return None
    before_cost = paths.copy()
    before_cost[:, plan.spend_day - 1:] += plan.cost
    prior_shortage = np.minimum.accumulate(before_cost, axis=1) < 0
    later_low = np.minimum.accumulate(before_cost[:, ::-1], axis=1)[:, ::-1]
    shortage = later_low < plan.cost
    shortage[:, 1:] |= prior_shortage[:, :-1]
    counts = shortage.sum(axis=0)
    best = int(counts.argmin())
    return dict(day=best + 1, risk=round(float(counts[best] * 100 / len(paths)), 1),
                rates=np.round(counts * 100 / len(paths), 1).tolist())


def simulate(receipts, payments, balance, at, plan):
    rng = np.random.default_rng(SEED)
    n = plan.days
    # Extra column for events beyond the horizon.
    flows = np.zeros((PATHS, n + 1), dtype=np.int64)
    out = np.zeros(n + 1, dtype=np.int64)
    for amount, dates, probability in receipts:
        offsets = rng.choice(dates, size=PATHS, p=probability) + plan.shift
        values = (amount * (100 - plan.haircut) + 50) // 100
        flows[np.arange(PATHS), np.minimum(offsets - 1, n)] += values
    for day, amount in payments:
        out[min(day - 1, n)] += amount
    out[plan.spend_day - 1] += plan.cost
    incoming = flows[:, :n].mean(axis=0)
    outgoing = out[:n]
    paths = balance + np.cumsum(flows[:, :n] - outgoing, axis=1)
    mean = paths.mean(axis=0)
    p10, p90 = np.percentile(paths, [10, 90], axis=0)
    lowest = int(mean.argmin())
    shortage = (paths < 0).any(axis=1)
    day = lambda idx: at + timedelta(days=idx + 1)
    return dict(
        risk=round(100 * float(shortage.mean()), 1), paths=PATHS, end=round(mean[-1]),
        timing=timing(paths, plan),
        minimum=round(mean[lowest]), low_date=day(lowest),
        incoming=round(incoming.sum()), outgoing=int(outgoing.sum()),
        series=[dict(date=day(j), mean=round(mean[j]), low=round(p10[j]), high=round(p90[j]),
                     incoming=round(incoming[j]), outgoing=int(outgoing[j]),
                     negative=round(float(100 * np.mean(paths[:, j] < 0)), 1))
                for j in range(n)]
    )


def snapshot(rows, at, balance, plan: Plan):
    distributions, model = predict(rows, at)
    history = []
    prior = balance
    settled = {}
    receipts, payments, upcoming = [], [], []
    for key, row in rows:
        if row.paid:
            pair = settled.setdefault(row.paid, [0, 0])
            pair[int(row.kind == "out")] += row.amount
            continue
        due_day = (row.due - at).days
        if row.kind == "in":
            dates, probability, rare, fallback = distributions[key]
            receipts.append((row.amount, dates, probability))
            predicted = round(float(dates @ probability))
            late = round(float(probability[dates > due_day].sum() * 100), 1)
        else:
            predicted = max(1, due_day)
            payments.append((predicted, row.amount))
            rare, fallback, late = False, False, None
        upcoming.append(dict(id=key, **row.model_dump(), overdue=due_day < 0,
                             expected=at + timedelta(days=predicted), late=late,
                             unusual=rare, fallback=fallback))
    for i in range(15):
        on = at - timedelta(days=i)
        inc, out = settled.get(on, [0, 0])
        history.append(dict(date=on, mean=prior, incoming=inc, outgoing=out))
        prior -= inc - out
    upcoming.sort(key=lambda x: (x['due'], -x['amount']))
    base = simulate(receipts, payments, balance, at, Plan(days=plan.days))
    case = simulate(receipts, payments, balance, at, plan) if plan.cost or plan.haircut or plan.shift else None
    return dict(base=base, case=case, history=history[::-1], model=model, upcoming=upcoming)
