from abc import ABC, abstractmethod

from inventory import Inventory
from models import Quote, Signal


class Strategy(ABC):
    def __init__(self, inventory: Inventory) -> None:
        self._inventory: Inventory = inventory

    @abstractmethod
    def generate_signal(self, quote: Quote) -> Signal | None:
        pass


class SkewMarketMaker(Strategy):
    def __init__(
        self,
        inventory: Inventory,
        half_spread_bps: float = 0.1,
        skew_bps: float = 5.0,
        order_qty: float = 1.0,
    ) -> None:
        super().__init__(inventory)
        self._half_spread_pct = half_spread_bps / 10000.0
        self._skew_pct = skew_bps / 10000.0
        self._order_qty = order_qty
        self._last_bid = 0.0
        self._last_ask = 0.0

    def generate_signal(self, quote: Quote) -> Signal | None:
        mid_price = (quote.bid_price + quote.ask_price) / 2.0
        curr_pos = self._inventory.position.qty
        skew_factor = mid_price * self._skew_pct
        reservation_price = mid_price - (curr_pos * skew_factor)
        spread_amount = mid_price * self._half_spread_pct
        bid_price = round(min(reservation_price - spread_amount, quote.bid_price), 2)
        ask_price = round(max(reservation_price + spread_amount, quote.ask_price), 2)
        if abs(bid_price - self._last_bid) < 30.0 and abs(ask_price - self._last_ask) < 30.0:
            return None
        self._last_bid = bid_price
        self._last_ask = ask_price
        return Signal(
            symbol=quote.symbol,
            event_time=quote.event_time,
            bid_price=bid_price,
            ask_price=ask_price,
            target_qty=self._order_qty,
        )
