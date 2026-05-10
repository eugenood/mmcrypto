import asyncio
from datetime import datetime

from rich.live import Live
from rich.table import Table

from feed import BinanceQuoteFeed
from gateway import Gateway
from inventory import Inventory
from models import Order, OrderStatus, Signal
from oms import OrderManagementSystem
from strategy import Strategy


class Orchestrator:
    def __init__(
        self,
        feed: BinanceQuoteFeed,
        inventory: Inventory,
        strategy: Strategy,
        oms: OrderManagementSystem,
        gateway: Gateway,
    ) -> None:
        self._feed: BinanceQuoteFeed = feed
        self._inventory: Inventory = inventory
        self._strategy: Strategy = strategy
        self._oms: OrderManagementSystem = oms
        self._gateway: Gateway = gateway
        self._latest_signal: Signal | None = None
        self._latest_bid_order: Order | None = None
        self._latest_ask_order: Order | None = None

    async def start(self) -> None:
        asyncio.create_task(self._start_dashboard())
        while True:
            quote = await self._feed.get()
            self._gateway.process_quote(quote)
            signal = self._strategy.generate_signal(quote)
            if not signal:
                continue
            self._latest_signal = signal
            bid_order, ask_order = self._oms.generate_orders(signal)
            if bid_order or ask_order:
                for active_id in self._oms.active_order_ids:
                    self._gateway.cancel_order(active_id)
            if bid_order:
                self._latest_bid_order = bid_order
                self._gateway.place_order(bid_order, self._handle_executed_order)
            if ask_order:
                self._latest_ask_order = ask_order
                self._gateway.place_order(ask_order, self._handle_executed_order)

    async def _start_dashboard(self, refresh_per_second: float = 10.0) -> None:
        with Live(self._generate_dashboard_table(), refresh_per_second=refresh_per_second) as live:
            while True:
                live.update(self._generate_dashboard_table())
                await asyncio.sleep(1.0 / refresh_per_second)

    def _generate_dashboard_table(self) -> Table:
        table = Table()
        table.add_column("Key", width=15)
        table.add_column("Value", width=25, justify="right")
        if quote := self._feed.latest_quote:
            table.add_row("Event Time", self._format_event_time(quote.event_time))
            table.add_row("Quote Bid", f"{quote.bid_qty:.2f} @ {quote.bid_price:,.2f} ($)")
            table.add_row("Quote Ask", f"{quote.ask_qty:.2f} @ {quote.ask_price:,.2f} ($)")
            table.add_section()
        if self._latest_signal:
            table.add_row("Event Time", self._format_event_time(self._latest_signal.event_time))
            table.add_row("Signal Bid", f"{self._latest_signal.bid_price:,.2f} ($)")
            table.add_row("Signal Ask", f"{self._latest_signal.ask_price:,.2f} ($)")
            table.add_section()
        if self._latest_bid_order:
            table.add_row("Event Time", self._format_event_time(self._latest_bid_order.event_time))
            table.add_row("Order Bid", f"{self._latest_bid_order.price:,.2f} ($)")
            table.add_section()
        if self._latest_ask_order:
            table.add_row("Event Time", self._format_event_time(self._latest_ask_order.event_time))
            table.add_row("Order Ask", f"{self._latest_ask_order.price:,.2f} ($)")
            table.add_section()
        table.add_row("Position", f"{self._inventory.position.qty:+.2f}")
        table.add_row("Avg Cost", f"{self._inventory.position.avg_cost:,.2f} ($)")
        table.add_section()
        realized_pnl = self._inventory.position.realized_pnl
        unrealized_pnl = 0.0
        if quote := self._feed.latest_quote:
            mid_price = (quote.bid_price + quote.ask_price) / 2.0
            unrealized_pnl = self._inventory.position.qty * (mid_price - self._inventory.position.avg_cost)
        table.add_row("Realized PnL", f"{realized_pnl:+,.2f} ($)", style="green" if realized_pnl >= 0 else "red")
        table.add_row("Unrealized PnL", f"{unrealized_pnl:+,.2f} ($)", style="green" if unrealized_pnl >= 0 else "red")
        return table

    def _format_event_time(self, event_time: int) -> str:
        return datetime.fromtimestamp(event_time / 1000.0).strftime("%H:%M:%S.%f")[:-3]

    def _handle_executed_order(self, executed_order: Order) -> None:
        self._oms.remove_order(executed_order)
        if executed_order.status == OrderStatus.FILLED:
            self._inventory.update(executed_order)
