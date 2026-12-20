from app.models.krs import (
    KRS,
    KRSDetail,
    KRSStatus,
    MataKuliah,
    SkalaNilai,
    prerequisite,
)
from app.models.pmb import (
    CalonMahasiswa,
    JalurMasuk,
    NimCounter,
    ProgramStudi,
    StatusPMB,
)

__all__ = [
    "ProgramStudi",
    "JalurMasuk",
    "CalonMahasiswa",
    "NimCounter",
    "StatusPMB",
    "KRSStatus",
    "MataKuliah",
    "prerequisite",
    "KRS",
    "KRSDetail",
    "SkalaNilai",
]
