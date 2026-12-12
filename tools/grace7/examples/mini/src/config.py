# <module-contract id="M-CONFIG" version="1.0.0" role="runtime">
#   <purpose>Читает настройки загрузки из окружения и отдаёт неизменяемый объект</purpose>
#   <scope>переменные окружения, значения по умолчанию, проверка диапазонов</scope>
#   <export>load_config() -> Config</export>
#   <log-codes>CFG.LOADED CFG.INVALID</log-codes>
# </module-contract>
from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Config:
    retries: int
    timeout_s: float


def load_config() -> Config:
    retries = int(os.environ.get("UPLOAD_RETRIES", "3"))
    timeout_s = float(os.environ.get("UPLOAD_TIMEOUT_S", "5"))
    if not 1 <= retries <= 10:
        raise ValueError("UPLOAD_RETRIES вне 1..10")
    return Config(retries=retries, timeout_s=timeout_s)
