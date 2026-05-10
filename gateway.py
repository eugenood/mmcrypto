import copy
from typing import Callable

from models import Order, OrderStatus, Quote


class Gateway:
    def __init__(self) -> None:
        self._open_orders: dict[str, tuple[Order, Callable[[Order], None]]] = {}

    def place_order(self, order: Order, on_executed: Callable[[Order], None]) -> None:
        self._open_orders[order.id] = (order, on_executed)

    def cancel_order(self, order_id: str) -> bool:
        if order_id in self._open_orders:
            order, on_executed = self._open_orders[order_id]
            executed_order = copy.copy(order)
            executed_order.status = OrderStatus.CANCELLED
            del self._open_orders[order_id]
            on_executed(executed_order)
            return True
        return False

    def process_quote(self, quote: Quote) -> None:
        for order_id, (order, on_executed) in list(self._open_orders.items()):
            if order.qty > 0.0 and quote.ask_price <= order.price:
                executed_order = copy.copy(order)
                executed_order.price = quote.ask_price
                executed_order.status = OrderStatus.FILLED
                del self._open_orders[order_id]
                on_executed(executed_order)
            if order.qty < 0.0 and quote.bid_price >= order.price:
                executed_order = copy.copy(order)
                executed_order.price = quote.bid_price
                executed_order.status = OrderStatus.FILLED
                del self._open_orders[order_id]
                on_executed(executed_order)
