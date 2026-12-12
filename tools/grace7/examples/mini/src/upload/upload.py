# <module-contract id="M-UPLOAD" version="1.2.0" role="runtime">
#   <purpose>Загружает файл с повторами при сетевых сбоях</purpose>
#   <scope>повторы по Config.retries, проверка контрольной суммы, итоговый статус</scope>
#   <depends>M-CONFIG M-STORAGE</depends>
#   <export>upload_file(path) -> UploadResult</export>
#   <req>REQ-0001</req>
#   <log-codes>UPL.START UPL.RETRY UPL.DONE UPL.FAIL</log-codes>
# </module-contract>
from dataclasses import dataclass


@dataclass
class UploadResult:
    ok: bool
    attempts: int
