"""Regression tests for Issue 3: wages apply even with no sales, cash of
exactly zero is not bankruptcy, and ingredient losses round up correctly."""
import unittest
from bakery import Bakery


class Issue3ReconciliationTests(unittest.TestCase):

    def _no_sales_decision(self):
        return {"workforce": 1, "sales": {"loaf": 0, "bun": 0, "slice": 0},
                "purchases": {"flour": 0, "butter": 0, "fruit": 0}}

    def _default_demand(self):
        return {"loaf": 10, "bun": 10, "slice": 10}

    def test_wages_are_charged_even_with_no_sales(self):
        """Employees are paid for the week regardless of whether anything sold."""
        bakery = Bakery(duration=1, initial_cash=100000,
                         initial_stock={"flour": 100, "butter": 20, "fruit": 20})

        record = bakery.step(self._no_sales_decision(), self._default_demand())

        self.assertEqual(record["revenue"], 0)
        self.assertEqual(record["wages"], Bakery.COST_PER_WORKER)
        self.assertEqual(record["closing_cash"], 100000 - Bakery.COST_PER_WORKER - Bakery.WEEKLY_RENT)

    def test_exact_zero_closing_cash_is_not_bankruptcy(self):
        """Cash landing at exactly zero after charges must not mark the bakery bankrupt."""
        # Starting cash chosen so wages + rent bring it to exactly zero.
        starting_cash = Bakery.COST_PER_WORKER + Bakery.WEEKLY_RENT
        bakery = Bakery(duration=3, initial_cash=starting_cash,
                         initial_stock={"flour": 100, "butter": 20, "fruit": 20})

        record = bakery.step(self._no_sales_decision(), self._default_demand())

        self.assertEqual(record["closing_cash"], 0)
        self.assertFalse(record["bankrupt"])
        self.assertFalse(bakery.bankrupt)
        self.assertFalse(bakery.is_stopped())

    def test_one_cash_short_of_charges_is_bankruptcy(self):
        """Cash landing one pence below zero after charges must mark the bakery bankrupt."""
        # One pence short of covering wages + rent should tip it into bankruptcy.
        starting_cash = Bakery.COST_PER_WORKER + Bakery.WEEKLY_RENT - 1
        bakery = Bakery(duration=3, initial_cash=starting_cash,
                         initial_stock={"flour": 100, "butter": 20, "fruit": 20})

        record = bakery.step(self._no_sales_decision(), self._default_demand())

        self.assertTrue(record["bankrupt"])
        self.assertTrue(bakery.bankrupt)
        self.assertTrue(bakery.is_stopped())

    def test_small_remaining_quantity_rounds_up_when_discarded(self):
        """A single unit left with a non-zero loss percentage must discard, not survive."""
        bakery = Bakery(duration=1, initial_cash=100000,
                         initial_stock={"flour": 100, "butter": 1, "fruit": 20})

        record = bakery.step(self._no_sales_decision(), self._default_demand())

        # 1 unit at 10% loss should round up to a full unit discarded, not zero.
        self.assertEqual(record["discarded"]["butter"], 1)
        self.assertEqual(record["closing_stock"]["butter"], 0)

    def test_full_hand_calculated_week(self):
        """Hand-calculated end-to-end reconciliation across revenue, charges and stock."""
        bakery = Bakery(duration=1, initial_cash=100000,
                         initial_stock={"flour": 100, "butter": 20, "fruit": 20})
        decision = {"workforce": 1, "sales": {"loaf": 2, "bun": 1, "slice": 0},
                    "purchases": {"flour": 10, "butter": 0, "fruit": 0}}
        demand = self._default_demand()

        record = bakery.step(decision, demand)

        # Work out every expected figure independently of the application code.
        expected_revenue = 2 * 350 + 1 * 250
        expected_wages = Bakery.COST_PER_WORKER
        expected_rent = Bakery.WEEKLY_RENT
        expected_consumed_flour = 2 * 4 + 1 * 2
        expected_consumed_butter = 1 * 1

        self.assertEqual(record["revenue"], expected_revenue)
        self.assertEqual(record["wages"], expected_wages)
        self.assertEqual(record["rent"], expected_rent)
        self.assertEqual(record["consumed"]["flour"], expected_consumed_flour)
        self.assertEqual(record["consumed"]["butter"], expected_consumed_butter)

        expected_closing_cash = (100000 + expected_revenue - expected_wages
                                 - expected_rent - 10 * 10)
        self.assertEqual(record["closing_cash"], expected_closing_cash)

        remaining_flour_after_sales