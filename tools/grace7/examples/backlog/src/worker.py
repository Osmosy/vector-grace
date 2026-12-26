# <module-contract id="M-WORKER" version="1.0.0" role="runtime">
#   <purpose>Разбирает очередь заданий порциями не больше своей мощности</purpose>
#   <scope>очередь в памяти, обработка по часам, снимок состояния после каждого часа</scope>
#   <depends>M-LOG</depends>
#   <export>Worker</export>
#   <req>REQ-0001</req>
#   <log-codes>WRK.SNAPSHOT</log-codes>
# </module-contract>
from collections import deque
from datetime import datetime

from src import log


class Worker:
    def __init__(self, capacity_per_hour: int):
        self.capacity = capacity_per_hour
        self.queue: deque[datetime] = deque()

    def hour(self, arrivals: list[datetime], now: datetime) -> dict:
        """Один час работы. Ошибок здесь не бывает: отставание видно только по снимкам."""
        self.queue.extend(arrivals)
        done = min(self.capacity, len(self.queue))
        for _ in range(done):
            self.queue.popleft()
        oldest = int((now - self.queue[0]).total_seconds()) if self.queue else 0
        return log.emit("M-WORKER", "WRK.SNAPSHOT", f"c-{now:%Y%m%d%H}", ts=now, req=["REQ-0001"],  # REQ-0001
                        evidence=True, human=f"в очереди {len(self.queue)}, старейшее задание ждёт {oldest} с",
                        detail={"depth": len(self.queue), "oldest_age_s": oldest, "arrived": len(arrivals),
                                "processed": done, "load": round(done / self.capacity, 4)})
