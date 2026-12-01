"""Regression tests for Issue 1: history must not retroactively change,
and separate bakeries must not share stock."""
import unittest
from bakery import Bakery


class Issue1IndependentStateTests(unittest.TestCase):

    def _simple_decision(self):
        # A small, safe decision reused across these tests - only the
        # setup around it differs from test to test.
        return {"workforce": 1, "sales": {"loaf": 1, "bun": 0, "slice": 0},
                "purchases": {"flour": 0, "butter": 0, "fruit": 0}}

    def _default_demand(self):
        return {"loaf": 10, "bun": 10, "slice": 10}

    def test_completed_record_does_not_change_after_later_weeks(self):
        """A stored weekly record should be frozen once that week completes."""
        bakery = Bakery(duration=3, initial_stock={"flour": 100, "butter": 20, "fruit": 20})
        decision, demand = self._simple_decision(), self._default_demand()

        bakery.step(decision, demand)
        # Take a snapshot of week one's closing stock right after it happens.
        first_week_snapshot = bakery.get_history()[0]["closing_stock"].copy()

        # Run two more weeks and make sure week one's record hasn't drifted.
        bakery.step(decision, demand)
        bakery.step(decision, demand)

        week_one_now = bakery.get_history()[0]["closing_stock"]
        self.assertEqual(week_one_now, first_week_snapshot)

    def test_two_default_bakeries_do_not_share_stock(self):
        """Two bakeries built without initial_stock must each start at full capacity independently."""
        first = Bakery(duration=1)
        second = Bakery(duration=1)

        # Trading in the first bakery should have zero effect on the second.
        first.step(self._simple_decision(), self._default_demand())

        self.assertEqual(second.get_stock()["flour"], 1000)

    def test_returned_history_record_copy_is_independent(self):
        """Mutating a record returned by get_history() must not affect stored history."""
        bakery = Bakery(duration=1, initial_stock={"flour": 100, "butter": 20, "fruit": 20})
        bakery.step(self._simple_decision(), self._default_demand())

        record = bakery.get_history()[0]
        # Tamper with the caller's copy directly.
        record["closing_stock"]["flour"] = 999999

        self.assertNotEqual(bakery.get_history()[0]["closing_stock"]["flour"], 999999)