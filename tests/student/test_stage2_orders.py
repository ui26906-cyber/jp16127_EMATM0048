"""Regression tests for Stage 2: advance-order fulfilment, rollback of
order status after a rejected decision, and compatibility with scenarios
that have no orders at all."""
import unittest
from bakery import Bakery
from replay import replay


class Stage2OrderTests(unittest.TestCase):

    def _no_sales_decision(self):
        return {"workforce": 1, "sales": {"loaf": 0, "bun": 0, "slice": 0},
                "purchases": {"flour": 0, "butter": 0, "fruit": 0}}

    def _default_demand(self):
        return {"loaf": 10, "bun": 10, "slice": 10}

    def test_order_fulfilled_in_full_consumes_resources_and_earns_revenue(self):
        """A due order with enough stock and minutes is fulfilled and recorded."""
        bakery = Bakery(duration=1, initial_cash=100000,
                         initial_stock={"flour": 20, "butter": 20, "fruit": 20},
                         orders=[{"id": "A", "product_id": "loaf", "quantity": 2, "collection_week": 1}])

        record = bakery.step(self._no_sales_decision(), self._default_demand())

        self.assertEqual(record["fulfilled_order_ids"], ["A"])
        self.assertEqual(record["missed_order_ids"], [])
        self.assertEqual(record["order_revenue"], 350 * 2)
        self.assertEqual(record["walk_in_revenue"], 0)
        self.assertEqual(record["revenue"], 350 * 2)
        self.assertEqual(record["consumed"]["flour"], 4 * 2)
        self.assertEqual(bakery.order_book.orders[0].status, "fulfilled")

    def test_order_missed_when_insufficient_stock_uses_no_resources(self):
        """An order that can't be covered is missed, and subsequent orders still get a chance."""
        bakery = Bakery(duration=1, initial_cash=100000,
                         initial_stock={"flour": 4, "butter": 20, "fruit": 20},
                         orders=[{"id": "A", "product_id": "loaf", "quantity": 2, "collection_week": 1},
                                 {"id": "B", "product_id": "loaf", "quantity": 1, "collection_week": 1}])

        # Only 4 flour units available - order A needs 8, order B needs 4.
        record = bakery.step(self._no_sales_decision(), self._default_demand())

        self.assertEqual(record["missed_order_ids"], ["A"])
        self.assertEqual(record["fulfilled_order_ids"], ["B"])
        self.assertEqual(record["order_revenue"], 350)
        self.assertEqual(bakery.order_book.orders[0].status, "missed")
        self.assertEqual(bakery.order_book.orders[1].status, "fulfilled")

    def test_order_not_due_this_week_stays_pending(self):
        """An order due in a later week must not be assessed early."""
        bakery = Bakery(duration=2, initial_cash=100000,
                         initial_stock={"flour": 20, "butter": 20, "fruit": 20},
                         orders=[{"id": "A", "product_id": "loaf", "quantity": 1, "collection_week": 2}])

        record = bakery.step(self._no_sales_decision(), self._default_demand())

        self.assertEqual(record["fulfilled_order_ids"], [])
        self.assertEqual(record["missed_order_ids"], [])
        self.assertEqual(bakery.order_book.orders[0].status, "pending")

    def test_rejected_decision_rolls_back_order_statuses(self):
        """A due order assessed tentatively must return to pending if the week's decision is invalid."""
        bakery = Bakery(duration=1, initial_cash=100000,
                         initial_stock={"flour": 20, "butter": 1, "fruit": 20},
                         orders=[{"id": "A", "product_id": "loaf", "quantity": 1, "collection_week": 1}])
        bad_decision = {"workforce": 1, "sales": {"loaf": 0, "bun": 5, "slice": 0},
                        "purchases": {"flour": 0, "butter": 0, "fruit": 0}}

        with self.assertRaises(ValueError):
            bakery.step(bad_decision, self._default_demand())

        # Even though order A was tentatively assessed, the whole week failed,
        # so it should still be waiting, untouched.
        self.assertEqual(bakery.order_book.orders[0].status, "pending")
        self.assertEqual(bakery.get_cash(), 100000)
        self.assertEqual(bakery.get_stock()["flour"], 20)
        self.assertEqual(bakery.get_history(), [])

    def test_rejected_decision_rolls_back_then_replacement_reassesses_order(self):
        """A valid replacement decision for the same week must reassess the same due order."""
        bakery = Bakery(duration=1, initial_cash=100000,
                         initial_stock={"flour": 20, "butter": 1, "fruit": 20},
                         orders=[{"id": "A", "product_id": "loaf", "quantity": 1, "collection_week": 1}])
        bad_decision = {"workforce": 1, "sales": {"loaf": 0, "bun": 5, "slice": 0},
                        "purchases": {"flour": 0, "butter": 0, "fruit": 0}}

        with self.assertRaises(ValueError):
            bakery.step(bad_decision, self._default_demand())

        # Try again with a decision that should actually succeed this time.
        record = bakery.step(self._no_sales_decision(), self._default_demand())

        self.assertEqual(record["fulfilled_order_ids"], ["A"])
        self.assertEqual(bakery.order_book.orders[0].status, "fulfilled")

    def test_no_orders_scenario_matches_stage1_fields(self):
        """A bakery with no orders must show zero order activity and walk-in revenue equal to total revenue."""
        bakery = Bakery(duration=1, initial_cash=100000,
                         initial_stock={"flour": 20, "butter": 20, "fruit": 20})
        decision = {"workforce": 1, "sales": {"loaf": 1, "bun": 0, "slice": 0},
                    "purchases": {"flour": 0, "butter": 0, "fruit": 0}}

        record = bakery.step(decision, self._default_demand())

        self.assertEqual(record["fulfilled_order_ids"], [])
        self.assertEqual(record["missed_order_ids"], [])
        self.assertEqual(record["order_revenue"], 0)
        self.assertEqual(record["walk_in_revenue"], record["revenue"])

    def test_replaying_stage1_scenario_without_orders_field_is_compatible(self):
        """A scenario JSON file with no orders field at all must still replay correctly."""
        scenario = {"duration": 1, "demands": [{"loaf": 10, "bun": 10, "slice": 10}]}
        decision = {"workforce": 1, "sales": {"loaf": 1, "bun": 0, "slice": 0},
                    "purchases": {"flour": 0, "butter": 0, "fruit": 0}}

        records = replay(scenario, [decision])

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["order_revenue"], 0)
        self.assertEqual(records[0]["walk_in_revenue"], records[0]["revenue"])