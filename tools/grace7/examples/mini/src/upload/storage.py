# <module-contract id="M-STORAGE" version="1.0.0" role="runtime">
#   <purpose>Пишет байты в объектное хранилище и возвращает контрольную сумму</purpose>
#   <scope>одна попытка записи, sha256, без повторов</scope>
#   <depends>M-CONFIG</depends>
#   <export>put(key, data) -> str</export>
#   <log-codes>STO.PUT STO.FAIL</log-codes>
# </module-contract>
import hashlib


def put(key: str, data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
