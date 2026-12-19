# <module-contract id="M-STORAGE" version="1.0.0" role="runtime">
#   <purpose>Пишет байты в объектное хранилище и возвращает контрольную сумму</purpose>
#   <scope>одна попытка записи, sha256, без повторов</scope>
#   <depends>M-LOG</depends>
#   <export>put(key, data, cid) -> str</export>
#   <decision>ADR-0002</decision>
#   <log-codes>STO.PUT STO.FAIL</log-codes>
# </module-contract>
import hashlib

from src.log import emit

backend: dict[str, bytes] = {}  # в примере хранилище — словарь в памяти


def put(key: str, data: bytes, cid: str) -> str:
    try:
        backend[key] = data
    except Exception as e:  # noqa: BLE001 — в реальном клиенте здесь сетевые ошибки
        emit("M-STORAGE", "STO.FAIL", cid, level="ERROR", detail={"key": key, "error": repr(e)})
        raise
    digest = hashlib.sha256(data).hexdigest()
    emit("M-STORAGE", "STO.PUT", cid, detail={"key": key, "bytes": len(data), "sha256": digest})
    return digest
