"""Query domain KRS berbasis SQLAlchemy 2.0 dan padanan raw SQL.

Seluruh query dirancang sebagai single-statement query (bebas N+1) dan
kompatibel untuk SQLite (development) maupun MySQL 8.0+ (produksi).
"""

from sqlalchemy import and_, exists, select, text
from sqlalchemy.orm import Session

from app.models.krs import KRS, KRSDetail, MataKuliah, SkalaNilai, prerequisite

# Padanan raw SQL untuk prasyarat_belum_lulus() (kompatibel MySQL & SQLite).
# Catatan penting:
# - Perbandingan kelulusan wajib melalui skala_nilai.bobot >= 2 (bukan string nilai >= 'C').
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
