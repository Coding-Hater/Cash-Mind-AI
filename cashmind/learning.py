"""Train an empirical payment-delay distribution using only known past outcomes."""
from collections import defaultdict
from datetime import timedelta
from functools import lru_cache
import math

import numpy as np
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import f1_score
from sklearn.tree import DecisionTreeClassifier

from .domain import Transaction as Tx

SEED = 286
FEATURES = ["Giá trị", "Kỳ hạn", "Thứ đến hạn", "Số hóa đơn cũ", "Độ trễ cũ", "Tỷ lệ trễ cũ"]


def features(items, past, at=None):
    # At training time each row sees only payments settled BEFORE issue.
    # At forecast time all active rows share the same end-of-day cutoff.
    known = sorted((x for x in past if x.paid), key=lambda x: x.paid)
    counts = defaultdict(lambda: [0, 0, 0])
    result = [None] * len(items)
    j = 0
    for index, row in sorted(enumerate(items), key=lambda pair: pair[1].issued):
        cutoff = at + timedelta(days=1) if at else row.issued
        while j < len(known) and known[j].paid < cutoff:
            tx = known[j]
            delay = (tx.paid - tx.due).days
            stats = counts[tx.party.casefold()]
            stats[0] += 1
            stats[1] += delay
            stats[2] += int(delay > 0)
            j += 1
        n, total, late = counts[row.party.casefold()]
        result[index] = [math.log1p(row.amount), (row.due - row.issued).days,
                         row.due.weekday(), n, total / n if n else 0, late / n if n else 0]
    return np.asarray(result, dtype=float).reshape(-1, len(FEATURES))


def delays(rows):
    return np.array([np.clip((x.paid - x.due).days, -90, 90) for x in rows], dtype=int)


def forest():
    return RandomForestClassifier(n_estimators=80, min_samples_leaf=6,
                                  max_depth=12, random_state=SEED, n_jobs=1)


def score(name, actual, estimate, probability):
    diff = estimate - actual
    return dict(name=name, mae=round(float(np.abs(diff).mean()), 2),
                rmse=round(float(np.sqrt((diff ** 2).mean())), 2),
                f1=round(float(f1_score(actual > 0, probability >= .5, zero_division=0)), 3),
                brier=round(float(np.mean((probability - (actual > 0)) ** 2)), 3))


def evaluate(history, today):
    """Out-of-time test on later issuance. Hold out recent, immature due dates."""
    mature = [x for x in history if (today - x.due).days >= 45]
    if len(mature) < 80:
        return None
    split = sorted(x.issued for x in mature)[int(.75 * len(mature))]
    train = [x for x in history if x.paid < split and x.issued < split]
    test = [x for x in mature if x.issued >= split]
    if len(train) < 40 or len(test) < 20:
        return None
    train_x, test_x = features(train, train), features(test, train)
    y, actual = delays(train), delays(test)
    zeros = np.zeros(len(test))
    metrics = [score("Đúng hạn", actual, zeros, zeros),
               score("Trung bình lịch sử", actual,
                     np.where(test_x[:, 3] > 0, test_x[:, 4], y.mean()),
                     np.where(test_x[:, 3] > 0, test_x[:, 5], (y > 0).mean()))]
    for name, model in [("Cây quyết định", DecisionTreeClassifier(min_samples_leaf=12, random_state=SEED)),
                        ("Random Forest", forest())]:
        model.fit(train_x, y)
        weights = model.predict_proba(test_x)
        metrics.append(score(name, actual, weights @ model.classes_, weights @ (model.classes_ > 0)))
    return dict(split=split, train=len(train), test=len(test), scores=metrics)


@lru_cache(maxsize=8)
def fit(history_key, today):
    history = [Tx.model_validate_json(item) for item in history_key]
    if len(history) < 40:
        return None, None, None, []
    matrix = features(history, history)
    model = forest().fit(matrix, delays(history))
    outliers = IsolationForest(n_estimators=60, contamination=.035, random_state=SEED)
    outliers.fit(matrix[:, :2])
    importance = sorted(zip(FEATURES, model.feature_importances_.tolist()),
                        key=lambda pair: -pair[1])
    return model, outliers, evaluate(history, today), importance


def predict(rows, today):
    history = [x for _, x in rows if x.kind == "in" and x.paid]
    upcoming = [(i, x) for i, x in rows if x.kind == "in" and not x.paid]
    key = tuple(sorted(x.model_dump_json() for x in history))
    model, outliers, metrics, importance = fit(key, today)
    info = dict(algorithm="Random Forest" if model else "Theo hạn thanh toán",
                history=len(history), evaluation=metrics, importance=importance)
    distributions = {}
    if upcoming:
        matrix = features([x for _, x in upcoming], history, today)
        probabilities = model.predict_proba(matrix) if model else None
        atypical = outliers.predict(matrix[:, :2]) if model else np.ones(len(matrix))
        for idx, (key, item) in enumerate(upcoming):
            due_day = (item.due - today).days
            weights = probabilities[idx] if model else np.array([1.])
            offsets = due_day + (model.classes_ if model else np.array([0]))
            valid = (offsets > 0) & (weights > 0)
            fallback = not model or not any(valid)
            if any(valid):
                dates, prob = offsets[valid], weights[valid] / weights[valid].sum()
            else:
                # No learned support after today. Flag the assumption explicitly.
                dates, prob = np.array([max(due_day, 7)]), np.array([1.])
            distributions[key] = (dates, prob, bool(atypical[idx] < 0), fallback)
    return distributions, info
