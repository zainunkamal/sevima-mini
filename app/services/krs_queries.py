"""Query domain KRS berbasis SQLAlchemy 2.0 dan padanan raw SQL.

Seluruh query dirancang sebagai single-statement query (bebas N+1) dan
kompatibel untuk SQLite (development) maupun MySQL 8.0+ (produksi).
"""

from sqlalchemy import and_, exists, select, text
from sqlalchemy.orm import Session

from app.models.krs import KRS, KRSDetail, KRSStatus, MataKuliah, SkalaNilai, prerequisite

# Padanan raw SQL untuk prasyarat_belum_lulus() (kompatibel MySQL & SQLite).
# Catatan penting:
# - Perbandingan kelulusan wajib melalui skala_nilai.bobot >= 2 (bukan string nilai >= 'C').
# - Hanya riwayat KRS yang sudah disetujui (k.status = 'approved') yang diakui lulus.
# - Baris krs_detail dengan nilai IS NULL otomatis tidak memenuhi syarat (dipertegas dengan
#   kd.nilai IS NOT NULL dan INNER JOIN ke skala_nilai).
# - Semester dibandingkan dengan '< :semester_aktif' (format 5 char YYYY[1|2], mis. '20251').
PRASYARAT_BELUM_LULUS_SQL = """
SELECT mk.nama
FROM prerequisite AS p
INNER JOIN mata_kuliah AS mk
    ON mk.kode_mk = p.kode_prasyarat
WHERE p.kode_mk = :kode_mk
  AND NOT EXISTS (
      SELECT 1
      FROM krs AS k
      INNER JOIN krs_detail AS kd
          ON kd.krs_id = k.id
      INNER JOIN skala_nilai AS sn
          ON sn.huruf = kd.nilai
      WHERE k.nim = :nim
        AND k.semester < :semester_aktif
        AND k.status = 'approved'
        AND kd.kode_mk = p.kode_prasyarat
        AND kd.nilai IS NOT NULL
        AND sn.bobot >= 2
  )
ORDER BY mk.nama ASC
"""


def prasyarat_belum_lulus(
    db: Session,
    nim: str,
    semester_aktif: str,
    kode_mk: str,
) -> list[str]:
    """Mengembalikan daftar nama mata kuliah prasyarat dari ``kode_mk`` yang
    belum lulus diambil oleh mahasiswa ``nim`` sebelum ``semester_aktif``.

    Kriteria terpenuhi (lulus):
      - Mahasiswa ``nim`` pernah mengambil ``p.kode_prasyarat`` pada semester
        sebelumnya (``krs.semester < semester_aktif``).
      - ``krs_detail.nilai`` tidak ``NULL`` dan memiliki ``skala_nilai.bobot >= 2``
        (minimal C).

    Menggunakan pola ``NOT EXISTS`` dalam satu query tunggal (tanpa N+1).
    """
    sudah_lulus_subq = (
        select(1)
        .select_from(KRS)
        .join(KRSDetail, KRSDetail.krs_id == KRS.id)
        .join(SkalaNilai, SkalaNilai.huruf == KRSDetail.nilai)
        .where(
            and_(
                KRS.nim == nim,
                KRS.semester < semester_aktif,
                KRS.status == KRSStatus.APPROVED,
                KRSDetail.kode_mk == prerequisite.c.kode_prasyarat,
                KRSDetail.nilai.is_not(None),
                SkalaNilai.bobot >= 2,
            )
        )
        .correlate(prerequisite)
    )

    stmt = (
        select(MataKuliah.nama)
        .select_from(prerequisite)
        .join(MataKuliah, MataKuliah.kode_mk == prerequisite.c.kode_prasyarat)
        .where(
            and_(
                prerequisite.c.kode_mk == kode_mk,
                ~exists(sudah_lulus_subq),
            )
        )
        .order_by(MataKuliah.nama.asc())
    )

    return list(db.scalars(stmt).all())


def prasyarat_belum_lulus_raw(
    db: Session,
    nim: str,
    semester_aktif: str,
    kode_mk: str,
) -> list[str]:
    """Padanan raw SQL dari ``prasyarat_belum_lulus()`` menggunakan bound parameters."""
    rows = db.execute(
        text(PRASYARAT_BELUM_LULUS_SQL),
        {
            "nim": nim,
            "semester_aktif": semester_aktif,
            "kode_mk": kode_mk,
        },
    ).scalars()
    return list(rows.all())


def prasyarat_belum_lulus_batch(
    db: Session,
    nim: str,
    semester_aktif: str,
    kode_mk_list: list[str],
) -> dict[str, list[str]]:
    """Versi batch bebas N+1 dari ``prasyarat_belum_lulus()`` untuk banyak mata kuliah sekaligus.

    Mengembalikan kamus ``{kode_mk: [nama_prasyarat_belum_lulus, ...]}`` dalam satu query
    tunggal memakai pola ``NOT EXISTS`` dan perbandingan ``skala_nilai.bobot >= 2``.
    """
    if not kode_mk_list:
        return {}

    sudah_lulus_subq = (
        select(1)
        .select_from(KRS)
        .join(KRSDetail, KRSDetail.krs_id == KRS.id)
        .join(SkalaNilai, SkalaNilai.huruf == KRSDetail.nilai)
        .where(
            and_(
                KRS.nim == nim,
                KRS.semester < semester_aktif,
                KRS.status == KRSStatus.APPROVED,
                KRSDetail.kode_mk == prerequisite.c.kode_prasyarat,
                KRSDetail.nilai.is_not(None),
                SkalaNilai.bobot >= 2,
            )
        )
        .correlate(prerequisite)
    )

    stmt = (
        select(prerequisite.c.kode_mk, MataKuliah.nama)
        .select_from(prerequisite)
        .join(MataKuliah, MataKuliah.kode_mk == prerequisite.c.kode_prasyarat)
        .where(
            and_(
                prerequisite.c.kode_mk.in_(kode_mk_list),
                ~exists(sudah_lulus_subq),
            )
        )
        .order_by(prerequisite.c.kode_mk.asc(), MataKuliah.nama.asc())
    )

    hasil: dict[str, list[str]] = {kode: [] for kode in kode_mk_list}
    for kode_mk, nama_prasyarat in db.execute(stmt).all():
        hasil[kode_mk].append(nama_prasyarat)
    return hasil
