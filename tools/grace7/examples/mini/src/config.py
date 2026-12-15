# <module-contract id="M-CONFIG" version="1.0.0" role="runtime">
#   <purpose>Читает настройки загрузки из окружения и отдаёт неизменяемый объект</purpose>
#   <scope>переменные окружения, значения по умолчанию, проверка диапазонов</scope>
#   <depends>M-LOG</depends>
#   <export>load_config(cid) -> Config</export>
#   <log-codes>CFG.LOADED CFG.INVALID</log-codes>
# </module-contract>
import os
from dataclasses import dataclass

from src.log import emit


@dataclass(frozen=True)
class Config:
    retries: int
    timeout_s: float


def load_config(cid: str) -> Config:
    retries = int(os.environ.get("UPLOAD_RETRIES", "3"))
    timeout_s = float(os.environ.get("UPLOAD_TIMEOUT_S", "5"))
    if not 1 <= retries <= 10:
        emit("M-CONFIG", "CFG.INVALID", cid, level="ERROR", detail={"retries": retries, "allowed": [1, 10]})
        raise ValueError("UPLOAD_RETRIES вне 1..10")
    emit("M-CONFIG", "CFG.LOADED", cid, detail={"retries": retries, "timeout_s": timeout_s})
    return Config(retries=retries, timeout_s=timeout_s)
