"""A single advance order for collection in a given week."""
from product import PRODUCTS


class Order:
    """One advance order: product, quantity, collection week and status."""

    def __init__(self, id, product_id, quantity, collection_week):
        # Status always starts pending; it only changes once the bakery
        # actually processes the week this order is due.
        self._validate_id(id)
        self._validate_product(product_id)
        self._validate_quantity(quantity)
        self._validate_collection_week(collection_week)

        self.id = id
        self.product_id = product_id
        self.quantity = quantity
        self.collection_week = collection_week
        self.status = "pending"

    def _validate_id(self, id):
        if type(id) is not str or id == "" or id != id.strip():
            raise ValueError("order id must be a non-empty string with no leading or trailing whitespace")

    def _validate_product(self, product_id):
        if product_id not in PRODUCTS:
            raise ValueError("product_id must be a known product")

    def _validate_quantity(self, quantity):
        if type(quantity) is not int or quantity <= 0:
            raise ValueError("quantity must be a positive integer")

    def _validate_collection_week(self, collection_week):
        if type(collection_week) is not int or not (1 <= collection_week <= 12):
            raise ValueError("collection_week must be an integer between 1 and 12")

    def is_due(self, week):
        """Whether this order is still pending and due for collection this week."""
        return self.status == "pending" and self.collection_week == week

    def mark_fulfilled(self):
        self.status = "fulfilled"

    def mark_missed(self):
        self.status = "missed"