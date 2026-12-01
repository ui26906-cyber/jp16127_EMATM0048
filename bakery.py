"""Weekly trading calculations, independent of terminal input and output."""
from copy import deepcopy
from ingredient import INGREDIENTS
from product import PRODUCTS
from validation import integer, validate_decision
from stock import Stock
from orderbook import OrderBook


class Bakery:
    """A bounded simulation with stock, cash, advance orders and completed weekly records."""
    # Fixed operating rates, in pence.
    WEEKLY_RENT = 5000
    COST_PER_WORKER = 10000

    def __init__(self, duration=6, initial_cash=100000, initial_stock=None, orders=None):
        self.duration = integer(duration, "duration", 1, 12)
        self._cash = integer(initial_cash, "initial_cash")
        self.stock = Stock(initial_stock)
        self.week = 1
        self.bankrupt = False
        self._history = []
        self.order_book = OrderBook(orders if orders is not None else [], self.duration)

    # ---- read-only inspection methods ----

    def get_stock(self):
        """Return the live stock dictionary; copy it to retain a snapshot."""
        return self.stock.quantities

    def get_cash(self):
        """Return the current cash balance in pence."""
        return self._cash

    def get_history(self):
        """Return independent record snapshots, so callers can't mutate stored history."""
        return deepcopy(self._history)

    def is_stopped(self):
        """Whether another trading week is forbidden."""
        return self.bankrupt or self.week > self.duration

    # ---- advance order processing ----

    def _process_due_orders(self, opening_stock, minutes_budget):
        """Tentatively fulfil or miss this week's due orders.

        Nothing here touches real bakery state yet; it works against a
        copy of stock so the whole week can still be rejected later
        without any order having actually changed anything.
        """
        due_orders = self.order_book.due_this_week(self.week)
        working_stock = dict(opening_stock)
        fulfilled, missed = [], []
        order_revenue, order_minutes = 0, 0
        order_consumed = dict.fromkeys(INGREDIENTS, 0)

        for order in due_orders:
            needed, minutes_needed = self._requirements_for(order)
            fits_stock = all(needed[k] <= working_stock[k] for k in INGREDIENTS)
            fits_minutes = (order_minutes + minutes_needed) <= minutes_budget
            if fits_stock and fits_minutes:
                self._apply_order_consumption(working_stock, order_consumed, needed)
                order_minutes += minutes_needed
                order_revenue += PRODUCTS[order.product_id].price * order.quantity
                fulfilled.append(order)
            else:
                missed.append(order)

        return fulfilled, missed, order_revenue, order_consumed, order_minutes, working_stock

    def _requirements_for(self, order):
        """Ingredients and minutes one order needs if it were fulfilled in full."""
        product = PRODUCTS[order.product_id]
        needed = {k: product.quantity_for(INGREDIENTS[k]) * order.quantity for k in INGREDIENTS}
        minutes_needed = product.minutes * order.quantity
        return needed, minutes_needed

    def _apply_order_consumption(self, working_stock, order_consumed, needed):
        for k in INGREDIENTS:
            working_stock[k] -= needed[k]
            order_consumed[k] += needed[k]

    # ---- walk-in sales ----

    def _walk_in_requirements(self, sales):
        consumed = {
            k: sum(PRODUCTS[p].quantity_for(INGREDIENTS[k]) * sales[p] for p in PRODUCTS)
            for k in INGREDIENTS
        }
        minutes = sum(PRODUCTS[p].minutes * sales[p] for p in PRODUCTS)
        return consumed, minutes

    # ---- purchasing ----

    def _apply_losses_and_purchases(self, after_sales, purchases, cash_after_charges):
        """Spoil ingredients, then validate and apply the week's purchases.

        Returns discarded, purchased and closing stock, or raises ValueError
        if the purchase doesn't fit capacity or cash.
        """
        discarded = self.stock.discarded(after_sales)
        after_losses = {k: after_sales[k] - discarded[k] for k in INGREDIENTS}
        if any(after_losses[k] + purchases[k] > INGREDIENTS[k].capacity for k in INGREDIENTS):
            raise ValueError("purchase exceeds capacity")
        purchases_cost = sum(INGREDIENTS[k].price * purchases[k] for k in INGREDIENTS)
        if purchases_cost > cash_after_charges:
            raise ValueError("purchase is unaffordable")
        purchased = dict(purchases)
        closing_stock = {k: after_losses[k] + purchased[k] for k in INGREDIENTS}
        return discarded, purchased, purchases_cost, closing_stock

    # ---- the main weekly step ----

    def step(self, decision, demand):
        """Validate and apply one complete week, returning a record dictionary.

        Everything that can still reject the decision is checked first,
        using local variables only. Real state (stock, cash, order status,
        history) is only written once we know the whole week will succeed.
        """
        if self.is_stopped():
            raise ValueError("simulation has stopped")

        workforce, sales, purchases = validate_decision(decision, demand)
        opening_stock = dict(self.stock.quantities)
        minutes_budget = workforce * 600

        (fulfilled, missed, order_revenue, order_consumed,
         order_minutes, stock_after_orders) = self._process_due_orders(opening_stock, minutes_budget)

        walk_in_consumed, walk_in_minutes = self._walk_in_requirements(sales)

        # Walk-in sales only get what's left after advance orders have had first claim.
        if any(walk_in_consumed[k] > stock_after_orders[k] for k in INGREDIENTS):
            raise ValueError("insufficient ingredients")
        if order_minutes + walk_in_minutes > minutes_budget:
            raise ValueError("insufficient labour")

        consumed = {k: order_consumed[k] + walk_in_consumed[k] for k in INGREDIENTS}
        minutes = order_minutes + walk_in_minutes
        after_sales = {k: stock_after_orders[k] - walk_in_consumed[k] for k in INGREDIENTS}

        walk_in_revenue = sum(PRODUCTS[p].price * sales[p] for p in PRODUCTS)
        revenue = order_revenue + walk_in_revenue
        wages = workforce * self.COST_PER_WORKER
        rent = self.WEEKLY_RENT
        cash_after_charges = self._cash + revenue - wages - rent
        bankrupt = cash_after_charges < 0

        discarded = dict.fromkeys(INGREDIENTS, 0)
        purchased = dict.fromkeys(INGREDIENTS, 0)
        purchases_cost = 0
        closing_stock = after_sales

        if not bankrupt:
            discarded, purchased, purchases_cost, closing_stock = self._apply_losses_and_purchases(
                after_sales, purchases, cash_after_charges)

        self._commit_week(opening_stock, closing_stock, cash_after_charges, purchases_cost,
                           bankrupt, fulfilled, missed)

        record = self._build_record(workforce, revenue, wages, rent, purchases_cost, sales,
                                     opening_stock, consumed, discarded, purchased, minutes,
                                     bankrupt, fulfilled, missed, order_revenue, walk_in_revenue)
        self._history.append(record)
        self.week += 1
        return deepcopy(record)

    def _commit_week(self, opening_stock, closing_stock, cash_after_charges, purchases_cost,
                      bankrupt, fulfilled, missed):
        """Write every piece of real state in one place, once nothing can fail anymore."""
        self._opening_cash_this_week = self._cash
        self._cash = cash_after_charges - purchases_cost
        self.stock.update(closing_stock)
        self.bankrupt = bankrupt
        for order in fulfilled:
            order.mark_fulfilled()
        for order in missed:
            order.mark_missed()

    def _build_record(self, workforce, revenue, wages, rent, purchases_cost, sales,
                       opening_stock, consumed, discarded, purchased, minutes,
                       bankrupt, fulfilled, missed, order_revenue, walk_in_revenue):
        return {
            "week": self.week, "opening_cash": self._opening_cash_this_week, "closing_cash": self._cash,
            "workforce": workforce, "revenue": revenue, "wages": wages, "rent": rent,
            "purchases_cost": purchases_cost, "sales": sales,
            "opening_stock": opening_stock, "consumed": consumed,
            "discarded": discarded, "purchased": purchased,
            "closing_stock": dict(self.stock.quantities), "minutes_used": minutes,
            "bankrupt": bankrupt,
            "fulfilled_order_ids": sorted(order.id for order in fulfilled),
            "missed_order_ids": sorted(order.id for order in missed),
            "order_revenue": order_revenue,
            "walk_in_revenue": walk_in_revenue,
        }