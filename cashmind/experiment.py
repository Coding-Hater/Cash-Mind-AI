"""Rebuild the artificial cohort and measure out-of-time invoice and cash errors.

Usage: python -m cashmind.experiment
"""
from collections import defaultdict
from datetime import timedelta
import json

import numpy as np

from .domain import DEMO_DATE, Plan, sample
from .forecast import snapshot
from .learning import predict


def backtest(rows, end):
    # 12 non-overlapping 30-day windows, with only invoices already issued at origin.
    errors = {key: [] for key in ("due", "client_average", "forest")}
    windows = []
    for months in range(12, 0, -1):
        origin = end - timedelta(days=30 * months)
        invoices = [(key, x) for key, x in rows if x.kind == "in" and x.issued <= origin]
        as_seen = [(key, x if x.paid and x.paid <= origin else x.model_copy(update={"paid": None}))
                   for key, x in invoices]
        known = defaultdict(list)
        lags = []
        for _, x in as_seen:
            if x.paid:
                lag = (x.paid - x.due).days
                known[x.party].append(lag)
                lags.append(lag)
        predictions, _ = predict(as_seen, origin)
        totals = {key: np.zeros(30) for key in errors}
        actual = np.zeros(30)
        days = np.arange(1, 31)
        for key, x in invoices:
            if key not in predictions:
                continue
            offset = (x.due - origin).days
            history = known[x.party] or lags
            estimated = offset + round(float(np.mean(history))) if history else offset
            totals["due"] += x.amount * (days >= max(1, offset))
            totals["client_average"] += x.amount * (days >= max(1, estimated))
            dates, probs, _, _ = predictions[key]
            totals["forest"] += x.amount * ((days[:, None] >= dates) @ probs)
            if x.paid:
                actual += x.amount * (days >= (x.paid - origin).days)
        for key, values in totals.items():
            errors[key].append(np.abs(values - actual))
        windows.append(dict(date=origin, count=len(predictions), actual_30=int(actual[-1]),
                            **{k: round(v[-1]) for k, v in totals.items()}))
    metrics = {k: dict(mae_daily=round(np.mean(v)), mae_7=round(np.mean(np.array(v)[:,6])),
                       mae_30=round(np.mean(np.array(v)[:,29]))) for k,v in errors.items()}
    return {"metrics_vnd":metrics, "origins":windows}


def run():
    rows = list(enumerate(sample()))
    data = snapshot(rows, DEMO_DATE, 132_000_000, Plan(cost=30_000_000, spend_day=5))
    return dict(sample="synthetic", as_of=DEMO_DATE,
                invoice=data["model"]["evaluation"], cash=backtest(rows, DEMO_DATE),
                **{name:{k:v for k,v in data[name].items() if k!="series"} for name in ("base","case")})


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False, default=str))
