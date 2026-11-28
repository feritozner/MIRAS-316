import asyncio
from collections import OrderedDict


class Batcher:
    """Farklı isteklerden gelen değerleri kısa sürede toplayıp toplu model çağrısına çevirir."""

    def __init__(self, get_pool, fn, workers, window=0.01, max_batch=256,
                 cache_max=50000, timeout=5.0):
        self.get_pool, self.fn, self.workers = get_pool, fn, workers
        self.window, self.max_batch, self.timeout = window, max_batch, timeout
        self.cache, self.cache_max = OrderedDict(), cache_max
        self.pending = {}   # metin -> Future (yolda olan veya sırada bekleyen)
        self.queue = []     # henüz havuza gönderilmemiş metinler
        self.timer = None
        self.tasks = set()

    def load(self) -> int:
        return len(self.pending)

    async def predict(self, texts):
        loop = asyncio.get_running_loop()
        res, futs = {}, {}
        for t in texts:
            if t in self.cache:
                self.cache.move_to_end(t)
                res[t] = self.cache[t]
            elif t in self.pending:
                futs[t] = self.pending[t]
            else:
                f = loop.create_future()
                f.add_done_callback(lambda f: f.cancelled() or f.exception())  # uyarıyı sustur
                self.pending[t] = f
                self.queue.append(t)
                futs[t] = f
        if self.queue:
            if len(self.queue) >= self.max_batch:
                loop.call_soon(self._flush)
            elif self.timer is None:
                self.timer = loop.call_later(self.window, self._flush)
        if futs:
            _, not_done = await asyncio.wait(futs.values(), timeout=self.timeout)
            if not_done:
                raise asyncio.TimeoutError
            for t, f in futs.items():
                res[t] = f.result()
        return res

    def _flush(self):
        if self.timer:
            self.timer.cancel()
            self.timer = None
        texts, self.queue = self.queue, []
        if not texts:
            return
        k = max(1, min(self.workers, len(texts) // 16))  # küçük parçalara bölme
        size = -(-len(texts) // k)
        loop = asyncio.get_running_loop()
        for i in range(0, len(texts), size):
            t = loop.create_task(self._run(texts[i:i + size]))
            self.tasks.add(t)
            t.add_done_callback(self.tasks.discard)

    async def _run(self, chunk):
        loop = asyncio.get_running_loop()
        try:
            preds = await loop.run_in_executor(self.get_pool(), self.fn, chunk)
        except Exception as e:
            for t in chunk:
                f = self.pending.pop(t, None)
                if f and not f.done():
                    f.set_exception(e)
            return
        for t, p in zip(chunk, preds):
            if len(t) <= 512:  # çok uzun değerleri önbellekte tutma
                self.cache[t] = p
            f = self.pending.pop(t, None)
            if f and not f.done():
                f.set_result(p)
        while len(self.cache) > self.cache_max:
            self.cache.popitem(last=False)