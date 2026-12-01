"""Regression tests for Issue 2: a rejected decision must leave the
bakery completely unchanged, including combined ingredient demand
and unaffordable/over-capacity purchases."""
import unittest
from bakery import Bakery


class Issue2RejectedDecisionsTests(unittest.TestCase):

    def _assert_state_untouched(self, bakery, expected_cash, expected_flour):
        # Shared checks used after every rejection: nothing should have moved.
        self.assertEqual(bakery.get_cash(), expected_cash)
        self.assertEqual(bakery.get_stock()["flour"], expected_flour)
        self.assertEqual(bakery.week, 1)
        self.assertEqual(bakery.get_history(), [])

    def test_combined_ingredient_demand_is_checked_not_per_product(self):
        """Two products that individually fit stock can still jointly exceed it."""
        bakery = Bakery(duration=1, initial_stock={"flour": 5, "butter": 20, "fruit": 20})
        decision = {"workforce": 1, "sales": {"loaf": 1, "bun": 1, "slice": 0},
                    "purchases": {"flour": 0, "butter": 0, "fruit": 0}}
        demand = {"loaf": 10, "bun": 10, "slice": 10}

        # One loaf (4 flour) and one bun (2 flour) individually fit 5 flour,
        # but together they need 6 - this should still be rejected.
        with self.assertRaises(ValueError):
            bakery.step(decision, demand)

        self._assert_state_untouched(bakery, expected_cash=100000, expected_flour=5)

    def test_decision_rejected_for_capacity_leaves_state_unchanged(self):
        """A purchase that exceeds capacity must be rejected without touching stock or cash."""
        bakery = Bakery(duration=1, initial_stock={"flour": 100, "butter": 20, "fruit": 20})
        decision = {"workforce": 1, "sales": {"loaf": 1, "bun": 0, "slice": 0},
                    "purchases": {"flour": 2000, "butter": 0, "fruit": 0}}
        demand = {"loaf": 10, "bun": 10, "slice": 10}

        with self.assertRaises(ValueError):
            bakery.step(decision, demand)

        self._assert_state_untouched(bakery, expected_cash=100000, expected_flour=100)

    def test_decision_rejected_for_unaffordable_purchase_leaves_state_unchanged(self):
        """A purchase costing more than remaining cash must be rejected without touching stock or cash."""
        bakery = Bakery(duration=1, initial_cash=20000,
                         initial_stock={"flour": 100, "butter": 20, "fruit": 20})
        decision = {"workforce": 1, "sales": {"loaf": 0, "bun": 0, "slice": 0},
                    "purchases": {"flour": 600, "butter": 0, "fruit": 0}}
        demand = {"loaf": 10, "bun": 10, "slice": 10}

        # Cash left after wages and rent is 5000 pence; 600 flour costs 6000 - too much.
        with self.assertRaises(ValueError):
            bakery.step(decision, demand)

        self._assert_state_untouched(bakery, expected_cash=20000, expected_flour=100)

    def test_replacement_decision_succeeds_after_rejection(self):
        """After a rejected decision, a valid replacement for the same week must work normally."""
        bakery = Bakery(duration=1, initial_stock={"flour": 5, "butter": 20, "fruit": 20})
        bad_decision = {"workforce": 1, "sales": {"loaf": 1, "bun": 1, "slice": 0},
                        "purchases": {"flour": 0, "butter": 0, "fruit": 0}}
        good_decision = {"workforce": 1, "sales": {"loaf": 1, "bun": 0, "slice": 0},
                         "purchases": {"flour": 0, "butter": 0, "fruit": 0}}
        demand = {"loaf": 10, "bun": 10, "slice": 10}

        with self.assertRaises(ValueError):
            bakery.step(bad_decision, demand)

        # Same week, a sensible replacement decision should go through fine.
        record = bakery.step(good_decision, demand)
        self.assertEqual(record["week"], 1)
        self.assertEqual(bakery.week, 2)