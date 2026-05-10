import json
from dataclasses import dataclass
from enum import Enum
from typing import NamedTuple


class Quote(NamedTuple):
    update_id: int
    event_time: int
    transaction_time: int
    symbol: str
    bid_price: float
    bid_qty: float
    ask_price: float
    ask_qty: float

    @classmethod
    def from_json(cls, raw_json: str | bytes) -> Quote:
        data = json.loads(raw_json)
        return Quote(
            update_id=int(data["u"]),
            event_time=int(data["E"]),
            transaction_time=int(data["T"]),
            symbol=str(data["s"]),
            bid_price=float(data["b"]),
            bid_qty=float(data["B"]),
            ask_price=float(data["a"]),
            ask_qty=float(data["A"]),
        )


@dataclass
class Position:
    qty: float = 0.0
    avg_cost: float = 0.0
    realized_pnl: float = 0.0


class Signal(NamedTuple):
    symbol: str
    event_time: int
    bid_price: float
    ask_price: float
    target_qty: float


class OrderStatus(Enum):
    NEW = 0
    FILLED = 1
    CANCELLED = 2


@dataclass
class Order:
    id: str
    symbol: str
    event_time: int
    price: float
    qty: float
    status: OrderStatus
