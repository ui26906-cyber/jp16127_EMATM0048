"""Ingredient stock and weekly losses."""
from ingredient import INGREDIENTS
from validation import quantities


class Stock:
    """Keeps track of one bakery's ingredient quantities and how they shrink each week."""

    def __init__(self, initial=None):
        # Every Stock builds its own dictionary here rather than sharing one,
        # otherwise two separate bakeries would end up editing the same stock.
        self.quantities = self._build_initial_quantities(initial)
        self._check_within_capacity()

    def _build_initial_quantities(self, initial):
        """Return a fresh quantities dict, either full capacity or the supplied values."""
        if initial is None:
            return {k: item.capacity for k, item in INGREDIENTS.items()}
        return quantities(initial, INGREDIENTS, "stock")

    def _check_within_capacity(self):
        """Reject a starting stock that's already over capacity for any ingredient."""
        if any(self.quantities[k] > INGREDIENTS[k].capacity for k in INGREDIENTS):
            raise ValueError("initial stock exceeds capacity")

    def update(self, remaining):
        """Overwrite the current stock with the given remaining quantities."""
        for ingredient in remaining:
            self.quantities[ingredient] = remaining[ingredient]

    def discarded(self, remaining):
        """Work out whole units lost to spoilage, rounding up rather than down.

        Rounding up means even a small leftover quantity with a non-zero
        loss percentage discards at least one unit, instead of silently
        surviving the week.
        """
        discarded = {}
        for ingredient in INGREDIENTS:
            quantity = remaining[ingredient]
            loss_percentage = INGREDIENTS[ingredient].loss_percentage
            discarded[ingredient] = (quantity * loss_percentage + 99) // 100
        return discarded