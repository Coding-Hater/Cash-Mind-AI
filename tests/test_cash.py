from datetime import timedelta
from unittest import TestCase
from pydantic import ValidationError

from cashmind.domain import DEMO_DATE as D, Transaction as Tx, Plan, sample
from cashmind.forecast import snapshot
from cashmind.learning import features


def item(amount, due, kind="in", paid=None):
    return Tx(kind=kind, amount=amount, party="A", category="Test", issued=D-timedelta(days=40),
              due=D+timedelta(days=due), paid=None if paid is None else D+timedelta(days=paid))


class ForecastTests(TestCase):
    def run_plan(self, *items, **params):
        return snapshot(list(enumerate(items)), D, 100, Plan(days=7, **params))

    def test_settled_items_do_not_reenter_forecast(self):
        report = self.run_plan(item(30, -1, paid=0), item(50, -2, "out", -1))
        self.assertEqual([x["mean"] for x in report["history"][-3:]], [120, 70, 100])
        self.assertEqual(report["base"]["end"], 100)
        self.assertIsNone(report["case"])

    def test_exact_day_and_horizon(self):
        b = self.run_plan(item(50, 7), item(110, 1, "out"), item(2000, 8))["base"]
        self.assertEqual((b["minimum"], b["end"], b["risk"]), (-10, 40, 100))
        self.assertEqual(b["series"][-1]["negative"], 0)

    def test_nonnegative_zero(self):
        b = self.run_plan(item(100, 0, "out"))["base"]
        self.assertEqual((b["end"], b["risk"]), (0, 0))

    def test_overdue_fallback(self):
        report = self.run_plan(item(10, -4), item(32, -5, "out"))
        self.assertEqual(report["base"]["series"][0]["outgoing"], 32)
        self.assertEqual(report["base"]["series"][-1]["incoming"], 10)
        self.assertTrue(report["upcoming"][1]["fallback"])

    def test_haircut_shift_and_cost(self):
        s = self.run_plan(item(100, 1), item(70, 7), cost=110, spend_day=2, shift=2, haircut=20)
        self.assertEqual(s["base"]["end"], 270)
        self.assertEqual(s["case"]["end"], 70)
        self.assertEqual(s["case"]["minimum"], -10)

    def test_best_day_agrees_with_each_independent_run(self):
        items = [item(110, 3), item(60, 2, "out"), item(10, 6)]
        timing = self.run_plan(*items, cost=90)["case"]["timing"]
        risks = [self.run_plan(*items, cost=90, spend_day=d)["case"]["risk"] for d in range(1,8)]
        self.assertEqual(timing["rates"], risks)
        self.assertEqual(timing["day"], 3)

    def test_reject_invalid(self):
        with self.assertRaises(ValidationError):
            Plan(days=7, spend_day=8)
        with self.assertRaises(ValidationError):
            item(0, 2)
        with self.assertRaises(ValueError):
            item(50, 1, paid=1).check_at(D)

    def test_no_future_history_features(self):
        settled = item(20, -6, paid=-3)
        target = item(20, 1)
        target.issued = D-timedelta(days=3)
        self.assertEqual(features([target], [settled])[0, 3], 0)
        self.assertEqual(features([target], [settled], at=D)[0, 3], 1)

    def test_repeatable_paths_and_bounds(self):
        rows = list(enumerate(sample()))
        s = snapshot(rows, D, 132_000_000, Plan(cost=30_000_000, spend_day=5))
        self.assertEqual(s["base"], snapshot(rows, D, 132_000_000, Plan())["base"])
        self.assertEqual(s["model"]["algorithm"], "Random Forest")
        self.assertGreater(s["model"]["evaluation"]["test"], 100)
        self.assertGreaterEqual(s["case"]["risk"], s["base"]["risk"])
        for i, (a, b) in enumerate(zip(s["base"]["series"], s["case"]["series"])):
            self.assertLessEqual(a["low"], a["high"])
            self.assertEqual(a["mean"]-b["mean"], 30_000_000 if i >= 4 else 0)
