"""A validated batch of advance orders for one bakery."""
from order import Order


class OrderBook:
    """Builds and holds Order objects from a batch of order records."""

    REQUIRED_FIELDS = {"id", "product_id", "quantity", "collection_week"}

    def __init__(self, records, duration):
        # The whole batch is validated up front. If any single record is
        # bad, nothing from the batch gets kept.
        if not isinstance(records, list):
            raise ValueError("orders must be a list")
        self.orders = self._build_orders(records, duration)

    def _build_orders(self, records, duration):
        orders = []
        seen_ids = set()
        for record in records:
            order = self._build_single_order(record, duration, seen_ids)
            seen_ids.add(order.id)
            orders.append(order)
        return orders

    def _build_single_order(self, record, duration, seen_ids):
        if not isinstance(record, dict) or set(record) != self.REQUIRED_FIELDS:
            raise ValueError("each order must contain id, product_id, quantity and collection_week")
        order = Order(record["id"], record["product_id"], record["quantity"], record["collection_week"])
        if order.collection_week > duration:
            raise ValueError("collection_week must not exceed the simulation duration")
        if order.id in seen_ids:
            raise ValueError("duplicate order id")
        return order

    def due_this_week(self, week):
        """Return pending orders due for collection this week, in ascending ID order.

        Sorting here means the bakery can just loop through these in the
        order it returns them, instead of sorting them itself every time.
        """
        due = [order for order in self.orders if order.is_due(week)]
        return sorted(due, key=lambda order: order.id)