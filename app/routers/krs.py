"""Router tipis FastAPI untuk modul Kartu Rencana Studi (KRS).

Router ini HANYA bertugas menerima request dan mendelegasikan ke KRSManager.
Translasi domain exception (`KRSError` dan turunannya) ke respons HTTP
ditangani secara polimorfik oleh global exception handler di `app/main.py`.
Tidak ada business logic di dalam router.
"""

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.krs import (
    AddCourseRequest,
    ApproveKRSRequest,
    KRSDetailOut,
    KRSOut,
    KRSRecommendationOut,
    KRSValidationReportOut,
    RecommendKRSRequest,
    ReviseKRSRequest,
    SubmitKRSRequest,
)
from app.services.krs_manager import KRSManager
from app.services.krs_recommender import KRSRecommender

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
    return KRSManager(db).add_course(
        nim=payload.nim,
        semester=payload.semester,
        kode_mk=payload.kode_mk,
    )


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
    KRSManager(db).remove_course(nim=nim, semester=semester, kode_mk=kode_mk)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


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
    errors = KRSManager(db).validate_krs(nim=nim, semester=semester)
    return KRSValidationReportOut(
        nim=nim,
        semester=semester,
        valid=len(errors) == 0,
        total_errors=len(errors),
        errors=errors,
    )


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
    return KRSManager(db).get_krs(nim=nim, semester=semester)


@router.post(
    "/{nim}/{semester}/submit",
    response_model=KRSOut,
    status_code=status.HTTP_200_OK,
    summary="Ajukan (Submit) KRS ke Dosen PA",
    description=(
        "Mengajukan KRS mahasiswa dari status `draft` atau `revision` menjadi `submitted` "
        "untuk diperiksa dan disetujui oleh dosen pembimbing akademik (PA).\n\n"
        "- Menjalankan validasi menyeluruh (mode collect-all) dan menolak KRS kosong.\n"
        "- Mencatat waktu pengajuan (`submitted_at`), menaikkan `version`, dan menulis log `KRSLog` "
        "dalam satu transaksi atomik."
    ),
    responses={
        400: {
            "description": (
                "KRS kosong, format semester/payload tidak valid, atau validasi mata kuliah gagal "
                "(perbaiki seluruh kesalahan yang dilaporkan lalu ajukan kembali)"
            ),
            "content": {
                "application/json": {
                    "example": {
                        "detail": (
                            "KRS tidak dapat diajukan karena belum memiliki mata kuliah. "
                            "Tambahkan minimal satu mata kuliah sebelum mengajukan KRS."
                        )
                    }
                }
            },
        },
        403: {
            "description": (
                "Pemohon bukan pemilik KRS (gunakan NIM pemilik KRS sendiri untuk mengajukan)"
            ),
            "content": {
                "application/json": {
                    "example": {
                        "detail": (
                            "Anda bukan pemilik KRS ini; mahasiswa hanya dapat mengajukan KRS miliknya sendiri."
                        )
                    }
                }
            },
        },
        404: {
            "description": (
                "Mahasiswa (NIM) atau KRS pada semester tersebut tidak ditemukan "
                "(pastikan NIM valid dan minimal satu mata kuliah sudah ditambahkan)"
            ),
            "content": {
                "application/json": {
                    "example": {
                        "detail": "KRS untuk NIM '20240010001' pada semester '20251' tidak ditemukan."
                    }
                }
            },
        },
        409: {
            "description": (
                "Transisi status tidak diizinkan (KRS sudah submitted/approved) atau konflik versi/kunci "
                "(muat ulang status KRS sebelum mencoba lagi)"
            ),
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Transisi tidak diizinkan: submitted -> submitted untuk aktor 'mahasiswa'."
                    }
                }
            },
        },
    },
)
def submit_krs(
    nim: NimPath,
    semester: SemesterPath,
    payload: SubmitKRSRequest = Body(default_factory=SubmitKRSRequest),
    db: Session = Depends(get_db),
) -> KRSOut:
    """Mendelegasikan pengajuan KRS ke KRSManager.submit_krs()."""
    return KRSManager(db).submit_krs(
        nim=nim,
        semester=semester,
        requester_nim=payload.requester_nim,
    )


@router.post(
    "/{nim}/{semester}/approve",
    response_model=KRSOut,
    status_code=status.HTTP_200_OK,
    summary="Setujui (Approve) KRS oleh Dosen PA",
    description=(
        "Menyetujui KRS mahasiswa dari status `submitted` menjadi `approved` (status akhir) "
        "oleh dosen pembimbing akademik (PA) yang terdaftar.\n\n"
        "- Memverifikasi kepemilikan dosen PA dan penguncian optimis (`version`).\n"
        "- Mencatat `approved_at`, `KRSLog` (`approve`), dan `Notifikasi` ke mahasiswa "
        "dalam satu transaksi atomik."
    ),
    responses={
        400: {
            "description": (
                "Payload atau parameter path tidak valid (pastikan `dosen_pa_id` terisi dan `version` >= 1)"
            ),
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Data permintaan yang dikirimkan tidak valid",
                        "errors": ["version: Input should be greater than or equal to 1"],
                    }
                }
            },
        },
        403: {
            "description": (
                "Dosen bukan dosen PA yang terdaftar pada KRS mahasiswa ini "
                "(hanya dosen PA terdaftar yang berwenang menyetujui)"
            ),
            "content": {
                "application/json": {
                    "example": {
                        "detail": (
                            "Anda bukan dosen PA mahasiswa ini; hanya dosen PA yang terdaftar "
                            "yang dapat menyetujui KRS."
                        )
                    }
                }
            },
        },
        404: {
            "description": (
                "Mahasiswa (NIM) atau KRS pada semester tersebut tidak ditemukan "
                "(periksa kembali NIM dan kode semester)"
            ),
            "content": {
                "application/json": {
                    "example": {
                        "detail": "KRS untuk NIM '20240010001' pada semester '20251' tidak ditemukan."
                    }
                }
            },
        },
        409: {
            "description": (
                "Versi KRS sudah berubah sejak halaman dibuka atau status KRS bukan `submitted` "
                "(muat ulang halaman KRS dan periksa ulang sebelum menyetujui)"
            ),
            "content": {
                "application/json": {
                    "example": {
                        "detail": (
                            "KRS telah berubah sejak halaman dibuka; silakan muat ulang sebelum menyetujui."
                        )
                    }
                }
            },
        },
    },
)
def approve_krs(
    nim: NimPath,
    semester: SemesterPath,
    payload: ApproveKRSRequest,
    db: Session = Depends(get_db),
) -> KRSOut:
    """Mendelegasikan persetujuan KRS ke KRSManager.approve_krs()."""
    return KRSManager(db).approve_krs(
        nim=nim,
        semester=semester,
        dosen_pa_id=payload.dosen_pa_id,
        version=payload.version,
    )


@router.post(
    "/{nim}/{semester}/revise",
    response_model=KRSOut,
    status_code=status.HTTP_200_OK,
    summary="Minta Revisi KRS oleh Dosen PA",
    description=(
        "Mengembalikan KRS mahasiswa dari status `submitted` ke `revision` beserta catatan perbaikan "
        "agar mahasiswa dapat mengubah mata kuliah dan mengajukan ulang.\n\n"
        "- Memverifikasi kepemilikan dosen PA, versi optimis (jika dikirim), dan catatan revisi wajib diisi.\n"
        "- Menyimpan `catatan_revisi`, `KRSLog` (`revise`), dan `Notifikasi` ke mahasiswa "
        "dalam satu transaksi atomik."
    ),
    responses={
        400: {
            "description": (
                "Catatan revisi kosong/terlalu pendek atau format payload tidak valid "
                "(isi catatan revisi minimal 3 karakter non-whitespace)"
            ),
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Catatan revisi wajib diisi dan tidak boleh kosong."
                    }
                }
            },
        },
        403: {
            "description": (
                "Dosen bukan dosen PA yang terdaftar pada KRS mahasiswa ini "
                "(hanya dosen PA terdaftar yang berwenang meminta revisi)"
            ),
            "content": {
                "application/json": {
                    "example": {
                        "detail": (
                            "Anda bukan dosen PA mahasiswa ini; hanya dosen PA yang terdaftar "
                            "yang dapat meminta revisi KRS."
                        )
                    }
                }
            },
        },
        404: {
            "description": (
                "Mahasiswa (NIM) atau KRS pada semester tersebut tidak ditemukan "
                "(periksa kembali NIM dan kode semester)"
            ),
            "content": {
                "application/json": {
                    "example": {
                        "detail": "KRS untuk NIM '20240010001' pada semester '20251' tidak ditemukan."
                    }
                }
            },
        },
        409: {
            "description": (
                "Versi KRS sudah berubah sejak halaman dibuka atau status KRS bukan `submitted` "
                "(muat ulang halaman KRS sebelum meminta revisi)"
            ),
            "content": {
                "application/json": {
                    "example": {
                        "detail": (
                            "KRS telah berubah sejak halaman dibuka; silakan muat ulang sebelum meminta revisi."
                        )
                    }
                }
            },
        },
    },
)
def revise_krs(
    nim: NimPath,
    semester: SemesterPath,
    payload: ReviseKRSRequest,
    db: Session = Depends(get_db),
) -> KRSOut:
    """Mendelegasikan permintaan revisi KRS ke KRSManager.revise_krs()."""
    return KRSManager(db).revise_krs(
        nim=nim,
        semester=semester,
        dosen_pa_id=payload.dosen_pa_id,
        catatan=payload.catatan,
        version=payload.version,
    )


@router.post(
    "/{nim}/{semester}/recommend",
    response_model=KRSRecommendationOut,
    status_code=status.HTTP_200_OK,
    summary="Rekomendasi Kombinasi KRS Optimal (Backtracking CSP)",
    description=(
        "Menghitung kombinasi mata kuliah KRS optimal menggunakan solver backtracking CSP.\n\n"
        "- Memprioritaskan mata kuliah `wajib` di atas `pilihan`.\n"
        "- Menegakkan seluruh constraint: tidak bentrok (irisan interval `<`), total SKS <= 24, "
        "dan prasyarat terpenuhi (`prasyarat_belum_lulus`).\n"
        "- Setiap hasil rekomendasi WAJIB diverifikasi oleh `KRSManager.validate_krs` "
        "(validator tetap pengambil keputusan akhir) sebelum dikembalikan maupun diterapkan "
        "jika `terapkan=true`."
    ),
    responses={
        400: {
            "description": (
                "Daftar mata kuliah wajib & pilihan sama-sama kosong, format semester tidak valid, "
                "atau hasil rekomendasi ditolak oleh KRSManager.validate_krs"
            ),
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Data permintaan yang dikirimkan tidak valid",
                        "errors": [
                            "input: Daftar mata kuliah wajib atau pilihan tidak boleh keduanya kosong"
                        ],
                    }
                }
            },
        },
        404: {
            "description": "Mahasiswa (NIM) tidak ditemukan atau belum memiliki NIM",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Mahasiswa dengan NIM '20260019999' tidak ditemukan atau belum memiliki NIM."
                    }
                }
            },
        },
        409: {
            "description": (
                "Gagal menerapkan rekomendasi (`terapkan=true`) karena KRS sudah berstatus "
                "`submitted`/`approved` atau terjadi konflik versi"
            ),
            "content": {
                "application/json": {
                    "example": {
                        "detail": (
                            "KRS berstatus 'submitted' sedang menunggu persetujuan dosen PA "
                            "sehingga tidak dapat diubah; minta dosen PA mengembalikan KRS ke "
                            "status 'revision' terlebih dahulu jika ingin mengubah mata kuliah."
                        )
                    }
                }
            },
        },
    },
)
def recommend_krs(
    nim: NimPath,
    semester: SemesterPath,
    payload: RecommendKRSRequest,
    db: Session = Depends(get_db),
) -> KRSRecommendationOut:
    """Mendelegasikan rekomendasi kombinasi KRS ke KRSRecommender.recommend()."""
    return KRSRecommender(db).recommend(
        nim=nim,
        semester=semester,
        wajib=payload.wajib,
        pilihan=payload.pilihan,
        terapkan=payload.terapkan,
    )
