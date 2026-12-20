import enum
from datetime import time
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    CheckConstraint,
    Column,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.pmb import CalonMahasiswa


class KRSStatus(str, enum.Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REVISION = "revision"


# Tabel asosiasi M:N self-referencing untuk prasyarat mata kuliah (tanpa class ORM).
# Semantik baris (kode_mk, kode_prasyarat):
#   - kode_mk        : mata kuliah yang MEMBUTUHKAN prasyarat (contoh: 'IF201' Struktur Data)
#   - kode_prasyarat : mata kuliah yang MENJADI prasyarat (contoh: 'IF101' Algoritma)
prerequisite = Table(
    "prerequisite",
    Base.metadata,
    Column(
        "kode_mk",
        String(10),
        ForeignKey("mata_kuliah.kode_mk", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "kode_prasyarat",
        String(10),
        ForeignKey("mata_kuliah.kode_mk", ondelete="CASCADE"),
        primary_key=True,
    ),
    CheckConstraint("kode_mk <> kode_prasyarat", name="ck_prerequisite_no_self"),
)


class MataKuliah(Base):
    __tablename__ = "mata_kuliah"

    kode_mk: Mapped[str] = mapped_column(String(10), primary_key=True)
    nama: Mapped[str] = mapped_column(String(100), nullable=False)
    sks: Mapped[int] = mapped_column(Integer, nullable=False)
    # Hari kuliah: 1 = Senin, 2 = Selasa, 3 = Rabu, 4 = Kamis, 5 = Jumat, 6 = Sabtu
    hari: Mapped[int] = mapped_column(Integer, nullable=False)
    jam_mulai: Mapped[time] = mapped_column(Time, nullable=False)
    jam_selesai: Mapped[time] = mapped_column(Time, nullable=False)

    # Self-referencing M:N relationship untuk daftar mata kuliah prasyarat.
    # Arah join untuk mk.prasyarat (mis. struktur_data.prasyarat -> [algoritma]):
    #   1. primaryjoin   : menghubungkan sisi kiri (MataKuliah asal, mis. Struktur Data / IF201)
    #                      ke kolom prerequisite.c.kode_mk.
    #   2. secondaryjoin : menghubungkan kolom prerequisite.c.kode_prasyarat ke sisi kanan
    #                      (MataKuliah target/prasyarat, mis. Algoritma / IF101).
    # Jika kedua join tertukar, maka struktur_data.prasyarat justru akan mencari mata kuliah
    # yang mensyaratkan Struktur Data (arah terbalik).
    prasyarat: Mapped[List["MataKuliah"]] = relationship(
        "MataKuliah",
        secondary=prerequisite,
        primaryjoin=lambda: MataKuliah.kode_mk == prerequisite.c.kode_mk,
        secondaryjoin=lambda: MataKuliah.kode_mk == prerequisite.c.kode_prasyarat,
        back_populates="dibutuhkan_oleh",
    )

    # Relasi kebalikan: mata kuliah lain yang mensyaratkan mata kuliah ini
    # (mis. algoritma.dibutuhkan_oleh -> [struktur_data]).
    dibutuhkan_oleh: Mapped[List["MataKuliah"]] = relationship(
        "MataKuliah",
        secondary=prerequisite,
        primaryjoin=lambda: MataKuliah.kode_mk == prerequisite.c.kode_prasyarat,
        secondaryjoin=lambda: MataKuliah.kode_mk == prerequisite.c.kode_mk,
        back_populates="prasyarat",
    )

    # Relasi 1:N ke KRSDetail
    krs_details: Mapped[List["KRSDetail"]] = relationship(
        "KRSDetail",
        back_populates="mata_kuliah",
    )

    __table_args__ = (
        CheckConstraint("sks BETWEEN 1 AND 4", name="ck_mata_kuliah_sks"),
        CheckConstraint("hari BETWEEN 1 AND 6", name="ck_mata_kuliah_hari"),
        CheckConstraint("jam_mulai < jam_selesai", name="ck_mata_kuliah_jam"),
    )

    def __repr__(self) -> str:
        return (
            f"<MataKuliah(kode_mk='{self.kode_mk}', nama='{self.nama}', "
            f"sks={self.sks}, hari={self.hari})>"
        )


class KRS(Base):
    __tablename__ = "krs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # Merujuk ke kolom UNIQUE calon_mahasiswa.nim (valid di SQLite & MySQL InnoDB).
    # Tidak perlu index=True terpisah karena uq_krs_nim_semester (nim, semester)
    # sudah mencakup prefix paling kiri (nim).
    nim: Mapped[str] = mapped_column(
        String(20),
        ForeignKey("calon_mahasiswa.nim", ondelete="RESTRICT"),
        nullable=False,
    )
    # Format semester 5 karakter (misal: '20251' = Ganjil 2025, '20252' = Genap 2025)
    semester: Mapped[str] = mapped_column(String(5), nullable=False)
    # Status KRS: Enum KRSStatus dengan default 'draft' dan CHECK constraint eksplisit
    status: Mapped[KRSStatus] = mapped_column(
        SAEnum(
            KRSStatus,
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
            native_enum=False,
            create_constraint=False,
            length=20,
        ),
        default=KRSStatus.DRAFT,
        server_default=KRSStatus.DRAFT.value,
        nullable=False,
    )
    dosen_pa: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    # Relasi ke mahasiswa pemilik KRS (via calon_mahasiswa.nim)
    mahasiswa: Mapped["CalonMahasiswa"] = relationship("CalonMahasiswa")

    # Relasi 1:N komposisi ke KRSDetail: hapus KRS atau lepas item akan menghapus detailnya
    details: Mapped[List["KRSDetail"]] = relationship(
        "KRSDetail",
        back_populates="krs",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint("nim", "semester", name="uq_krs_nim_semester"),
        CheckConstraint(
            "status IN ('draft', 'submitted', 'approved', 'revision')",
            name="ck_krs_status",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<KRS(id={self.id}, nim='{self.nim}', "
            f"semester='{self.semester}', status='{self.status}')>"
        )


class KRSDetail(Base):
    __tablename__ = "krs_detail"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # Tidak perlu index=True terpisah pada krs_id karena uq_krs_detail_krs_mk
    # (krs_id, kode_mk) dan ix_krs_detail_krs_mk_nilai sudah mencakup prefix krs_id.
    krs_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("krs.id", ondelete="CASCADE"),
        nullable=False,
    )
    kode_mk: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("mata_kuliah.kode_mk", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    # Nilai huruf (A/B/C/D/E), nullable sampai semester selesai & dosen menginput nilai
    nilai: Mapped[Optional[str]] = mapped_column(String(2), nullable=True)

    # Relasi ORM
    krs: Mapped["KRS"] = relationship("KRS", back_populates="details")
    mata_kuliah: Mapped["MataKuliah"] = relationship(
        "MataKuliah",
        back_populates="krs_details",
    )

    __table_args__ = (
        UniqueConstraint("krs_id", "kode_mk", name="uq_krs_detail_krs_mk"),
        CheckConstraint(
            "nilai IS NULL OR nilai IN ('A', 'B', 'C', 'D', 'E')",
            name="ck_krs_detail_nilai",
        ),
        Index("ix_krs_detail_krs_mk_nilai", "krs_id", "kode_mk", "nilai"),
    )

    def __repr__(self) -> str:
        return (
            f"<KRSDetail(id={self.id}, krs_id={self.krs_id}, "
            f"kode_mk='{self.kode_mk}', nilai={self.nilai!r})>"
        )


class SkalaNilai(Base):
    __tablename__ = "skala_nilai"

    huruf: Mapped[str] = mapped_column(String(2), primary_key=True)
    bobot: Mapped[int] = mapped_column(Integer, nullable=False)

    __table_args__ = (
        CheckConstraint("bobot BETWEEN 0 AND 4", name="ck_skala_nilai_bobot"),
    )

    def __repr__(self) -> str:
        return f"<SkalaNilai(huruf='{self.huruf}', bobot={self.bobot})>"
