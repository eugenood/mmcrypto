from models import Order, OrderStatus, Position


class Inventory:
    def __init__(self) -> None:
        self._cash: float = 0.0
        self._position: Position = Position()

    @property
    def cash(self) -> float:
        return self._cash

    @property
    def position(self) -> Position:
        return self._position

    def update(self, filled_order: Order) -> None:
        assert filled_order.status is OrderStatus.FILLED
        self._cash -= filled_order.qty * filled_order.price
        prev_qty = self._position.qty
        prev_avg_cost = self._position.avg_cost
        self._position.qty += filled_order.qty
        if prev_qty == 0.0:
            self._position.avg_cost = filled_order.price
            return
        is_same_direction = prev_qty * filled_order.qty > 0
        if is_same_direction:
            total_cost = abs(prev_qty) * prev_avg_cost + abs(filled_order.qty) * filled_order.price
            self._position.avg_cost = total_cost / abs(self._position.qty)
            return
        direction = 1.0 if prev_qty > 0 else -1.0
        closed_qty = direction * min(abs(prev_qty), abs(filled_order.qty))
        self._position.realized_pnl += closed_qty * (filled_order.price - prev_avg_cost)
        if self._position.qty == 0.0:
            self._position.avg_cost = 0.0
            return
        flipped_direction = prev_qty * self._position.qty < 0
        if flipped_direction:
            self._position.avg_cost = filled_order.price
