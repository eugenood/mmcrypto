from asyncio import Queue

import websockets

from models import Quote


class BinanceQuoteFeed:
    def __init__(self, symbol: str) -> None:
        self._symbol: str = symbol
        self._queue: Queue[Quote] = Queue()
        self._latest_quote: Quote | None = None

    @property
    def latest_quote(self) -> Quote | None:
        return self._latest_quote

    async def start(self) -> None:
        uri = f"wss://fstream.binance.com/public/ws/{self._symbol}@bookTicker"
        async with websockets.connect(uri, ping_interval=None) as conn:
            while True:
                raw_json = await conn.recv()
                self._latest_quote = Quote.from_json(raw_json)
                await self._queue.put(self._latest_quote)

    async def get(self) -> Quote:
        quote = await self._queue.get()
        return quote
