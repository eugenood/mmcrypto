import uuid

from inventory import Inventory
from models import Order, OrderStatus, Signal


class OrderManagementSystem:
    def __init__(self, inventory: Inventory, position_limit: float = 5.0, throttle_time: int = 100) -> None:
        self._inventory: Inventory = inventory
        self._position_limit: float = position_limit
        self._throttle_time: int = throttle_time
        self._active_orders: dict[str, Order] = {}
        self._latest_event_time: float = 0.0

    @property
    def active_order_ids(self) -> list[str]:
        return list(self._active_orders.keys())

    def remove_order(self, order: Order) -> None:
        if order.id in self._active_orders:
            del self._active_orders[order.id]

    def generate_orders(self, signal: Signal) -> tuple[Order | None, Order | None]:
        if self._is_throttled(signal):
            return None, None
        approved_bid_qty, approved_ask_qty = self._get_approved_qty(signal)
        bid_order, ask_order = None, None
        if approved_bid_qty > 0.0:
            bid_order = Order(
                id=uuid.uuid4().hex,
                symbol=signal.symbol,
                event_time=signal.event_time,
                price=signal.bid_price,
                qty=approved_bid_qty,
                status=OrderStatus.NEW,
            )
            self._active_orders[bid_order.id] = bid_order
            self._latest_event_time = signal.event_time
        if approved_ask_qty < 0.0:
            ask_order = Order(
                id=uuid.uuid4().hex,
                symbol=signal.symbol,
                event_time=signal.event_time,
                price=signal.ask_price,
                qty=approved_ask_qty,
                status=OrderStatus.NEW,
            )
            self._active_orders[ask_order.id] = ask_order
            self._latest_event_time = signal.event_time
        return bid_order, ask_order

    def _is_throttled(self, signal: Signal) -> bool:
        return signal.event_time < self._latest_event_time + self._throttle_time

    def _get_approved_qty(self, signal: Signal) -> tuple[float, float]:
        curr_qty = self._inventory.position.qty
        open_bid_qty = sum(order.qty for order in self._active_orders.values() if order.qty > 0.0)
        open_ask_qty = sum(order.qty for order in self._active_orders.values() if order.qty < 0.0)
        approved_bid_qty = min(signal.target_qty, max(0.0, self._position_limit - curr_qty - open_bid_qty))
        approved_ask_qty = max(-signal.target_qty, min(0.0, -self._position_limit - curr_qty - open_ask_qty))
        return approved_bid_qty, approved_ask_qty
