"""Router tipis FastAPI untuk modul Kartu Rencana Studi (KRS).

Router ini HANYA bertugas menerima request, mendelegasikan ke KRSManager,
dan menerjemahkan domain exception menjadi HTTPException (404/409/400).
Tidak ada business logic di dalam router.
"""

from typing import Annotated, NoReturn

from fastapi import APIRouter, Depends, HTTPException, Path, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.krs import (
    AddCourseRequest,
    KRSDetailOut,
    KRSOut,
    KRSValidationReportOut,
)
from app.services.krs_manager import (
    CourseNotFoundError,
    KRSError,
    KRSManager,
    KRSNotFoundError,
    KRSStatusError,
    KRSValidationError,
)

router = APIRouter(prefix="/api/krs", tags=["Kartu Rencana Studi (KRS)"])

NimPath = Annotated[
    str,
    Path(min_length=1, max_length=20, description="Nomor Induk Mahasiswa (NIM)"),
]
SemesterPath = Annotated[
    str,
    Path(
        min_length=5,
        max_length=5,
        pattern=r"^\d{4}[12]$",
        description="Kode semester 5 karakter (YYYY1=Ganjil, YYYY2=Genap, mis. '20251')",
    ),
]
KodeMKPath = Annotated[
    str,
    Path(min_length=1, max_length=10, description="Kode mata kuliah (mis. 'IF101')"),
]


def _handle_krs_error(exc: KRSError) -> NoReturn:
    """Menerjemahkan domain exception dari KRSManager menjadi HTTPException."""
    if isinstance(exc, (CourseNotFoundError, KRSNotFoundError)):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    if isinstance(exc, KRSStatusError):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    if isinstance(exc, KRSValidationError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=str(exc),
    ) from exc


@router.post(
    "/courses",
    response_model=KRSDetailOut,
    status_code=status.HTTP_201_CREATED,
    summary="Tambah Mata Kuliah ke KRS",
    description=(
        "Menambahkan satu mata kuliah ke KRS mahasiswa untuk semester tertentu.\n\n"
        "- Membuat header KRS berstatus `draft` secara otomatis jika belum ada.\n"
        "- Menjalankan rantai validasi fail-fast (duplikat, batas 24 SKS, prasyarat, bentrok jadwal) "
        "dalam satu transaksi terkunci (`SELECT ... FOR UPDATE`)."
    ),
    responses={
        400: {
            "description": "Validasi KRS gagal (MK duplikat, SKS > 24, prasyarat belum lulus, atau jadwal bentrok)",
            "content": {
                "application/json": {
                    "example": {"detail": "Prasyarat tidak terpenuhi: Algoritma"}
                }
            },
        },
        404: {
            "description": "Mahasiswa (NIM) atau mata kuliah tidak ditemukan",
            "content": {
                "application/json": {
                    "example": {"detail": "Mata kuliah dengan kode 'IF999' tidak ditemukan."}
                }
            },
        },
        409: {
            "description": "Status KRS bukan draft/revision sehingga tidak dapat diubah",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "KRS berstatus 'approved' tidak dapat diubah; perubahan hanya diizinkan pada status 'draft' atau 'revision'."
                    }
                }
            },
        },
    },
)
def add_course(
    payload: AddCourseRequest,
    db: Session = Depends(get_db),
) -> KRSDetailOut:
    """Mendelegasikan penambahan mata kuliah ke KRSManager.add_course()."""
    try:
        return KRSManager(db).add_course(
            nim=payload.nim,
            semester=payload.semester,
            kode_mk=payload.kode_mk,
        )
    except KRSError as exc:
        _handle_krs_error(exc)


@router.delete(
    "/{nim}/{semester}/courses/{kode_mk}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Hapus Mata Kuliah dari KRS",
    description=(
        "Menghapus satu mata kuliah dari KRS mahasiswa pada semester tertentu. "
        "Hanya diizinkan saat KRS berstatus `draft` atau `revision`."
    ),
    responses={
        204: {"description": "Mata kuliah berhasil dihapus dari KRS"},
        404: {
            "description": "Mahasiswa, KRS, atau mata kuliah pada KRS tidak ditemukan",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Mata kuliah 'IF101' tidak ditemukan pada KRS semester '20251'."
                    }
                }
            },
        },
        409: {
            "description": "Status KRS bukan draft/revision sehingga tidak dapat diubah",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "KRS berstatus 'submitted' tidak dapat diubah; perubahan hanya diizinkan pada status 'draft' atau 'revision'."
                    }
                }
            },
        },
    },
)
def remove_course(
    nim: NimPath,
    semester: SemesterPath,
    kode_mk: KodeMKPath,
    db: Session = Depends(get_db),
) -> Response:
    """Mendelegasikan penghapusan mata kuliah ke KRSManager.remove_course()."""
    try:
        KRSManager(db).remove_course(nim=nim, semester=semester, kode_mk=kode_mk)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except KRSError as exc:
        _handle_krs_error(exc)


@router.get(
    "/{nim}/{semester}/validate",
    response_model=KRSValidationReportOut,
    status_code=status.HTTP_200_OK,
    summary="Validasi Menyeluruh Isi KRS (Collect-All)",
    description=(
        "Memvalidasi seluruh mata kuliah yang tercantum pada KRS dalam mode collect-all "
        "(tidak berhenti di kegagalan pertama) sebelum mahasiswa mengajukan submit KRS."
    ),
    responses={
        404: {
            "description": "Mahasiswa (NIM) atau KRS pada semester tersebut tidak ditemukan",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "KRS untuk NIM '20240010001' pada semester '20251' tidak ditemukan."
                    }
                }
            },
        },
    },
)
def validate_krs(
    nim: NimPath,
    semester: SemesterPath,
    db: Session = Depends(get_db),
) -> KRSValidationReportOut:
    """Mendelegasikan validasi menyeluruh ke KRSManager.validate_krs()."""
    try:
        errors = KRSManager(db).validate_krs(nim=nim, semester=semester)
        return KRSValidationReportOut(
            nim=nim,
            semester=semester,
            valid=len(errors) == 0,
            total_errors=len(errors),
            errors=errors,
        )
    except KRSError as exc:
        _handle_krs_error(exc)


@router.get(
    "/{nim}/{semester}",
    response_model=KRSOut,
    status_code=status.HTTP_200_OK,
    summary="Lihat Isi KRS & Total SKS",
    description="Mengambil detail header KRS, daftar mata kuliah yang diambil, serta total SKS pada semester tersebut.",
    responses={
        404: {
            "description": "Mahasiswa (NIM) atau KRS pada semester tersebut tidak ditemukan",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "KRS untuk NIM '20240010001' pada semester '20251' tidak ditemukan."
                    }
                }
            },
        },
    },
)
def get_krs(
    nim: NimPath,
    semester: SemesterPath,
    db: Session = Depends(get_db),
) -> KRSOut:
    """Mendelegasikan pengambilan isi KRS ke KRSManager.get_krs()."""
    try:
        return KRSManager(db).get_krs(nim=nim, semester=semester)
    except KRSError as exc:
        _handle_krs_error(exc)
