import asyncio

from feed import BinanceQuoteFeed
from gateway import Gateway
from inventory import Inventory
from oms import OrderManagementSystem
from orchestrator import Orchestrator
from strategy import SkewMarketMaker


async def main() -> None:
    feed = BinanceQuoteFeed("btcusdt")
    inventory = Inventory()
    strategy = SkewMarketMaker(inventory)
    oms = OrderManagementSystem(inventory)
    gateway = Gateway()
    orchestrator = Orchestrator(
        feed=feed,
        inventory=inventory,
        strategy=strategy,
        oms=oms,
        gateway=gateway,
    )
    await asyncio.gather(
        feed.start(),
        orchestrator.start(),
    )


if __name__ == "__main__":
    asyncio.run(main())
