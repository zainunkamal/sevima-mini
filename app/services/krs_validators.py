"""Validasi penambahan mata kuliah ke KRS menggunakan pola Chain of Responsibility.

Modul ini murni domain logic (tanpa dependency ke FastAPI/HTTP) dan bekerja
secara fail-fast (berhenti pada kegagalan pertama) serta bebas N+1 query.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models.krs import MataKuliah
from app.services.krs_queries import prasyarat_belum_lulus, prasyarat_belum_lulus_batch

# Konstanta tunggal batas maksimal SKS per semester.
MAX_SKS: int = 24

NAMA_HARI: dict[int, str] = {
    1: "Senin",
    2: "Selasa",
    3: "Rabu",
    4: "Kamis",
    5: "Jumat",
    6: "Sabtu",
}


@dataclass(frozen=True)
class ValidationResult:
    """Hasil imutabel dari eksekusi validasi KRS."""

    ok: bool
    message: str = ""


@dataclass
class KRSContext:
    """Konteks data yang mengalir di sepanjang rantai validator KRS."""

    nim: str
    semester: str
    existing: list[MataKuliah]
    new_course: MataKuliah
    db: Session
    # Opsional: cache hasil batch prasyarat belum lulus ({kode_mk: [nama_prasyarat]})
    # atau data batch milik validator kustom agar mode collect-all bebas N+1.
    unmet_prerequisites_cache: Optional[dict[str, list[str]]] = None
    batch_data: dict[type[Validator], Any] = field(default_factory=dict)


class Validator(ABC):
    """Base handler Chain of Responsibility (Template Method untuk alur fail-fast)."""

    # True jika aturan bersifat agregat tingkat KRS (dievaluasi sekali di validate_krs)
    is_krs_level: bool = False

    def __init__(self) -> None:
        self._next: Optional[Validator] = None

    def set_next(self, nxt: Validator) -> Validator:
        """Menghubungkan validator berikutnya dan mengembalikannya agar dapat dirangkai."""
        self._next = nxt
        return nxt

    def validate(self, ctx: KRSContext) -> ValidationResult:
        """Menjalankan pemeriksaan saat ini; berhenti jika gagal atau di ujung rantai."""
        result = self._check(ctx)
        if not result.ok or self._next is None:
            return result
        return self._next.validate(ctx)

    def check_single(self, ctx: KRSContext) -> ValidationResult:
        """Antarmuka publik untuk menjalankan pemeriksaan satu validator tanpa meneruskan rantai."""
        return self._check(ctx)

    def check_all(self, ctx: KRSContext) -> list[ValidationResult]:
        """Mengembalikan seluruh kegagalan validator ini pada mode collect-all."""
        result = self._check(ctx)
        return [] if result.ok else [result]

    def prepare_batch(
        self,
        db: Session,
        nim: str,
        semester: str,
        courses: list[MataKuliah],
    ) -> Any:
        """Hook opsional untuk preload data batch (bebas N+1) sebelum mode collect-all."""
        return None

    @abstractmethod
    def _check(self, ctx: KRSContext) -> ValidationResult:
        """Aturan validasi spesifik yang diimplementasikan oleh tiap validator konkret."""


class DuplicateValidator(Validator):
    """Menolak penambahan mata kuliah yang sudah terdaftar di KRS semester berjalan."""

    def _check(self, ctx: KRSContext) -> ValidationResult:
        new_mk = ctx.new_course
        for mk in ctx.existing:
            if mk.kode_mk == new_mk.kode_mk:
                return ValidationResult(
                    ok=False,
                    message=f"Mata kuliah {new_mk.nama} ({new_mk.kode_mk}) sudah ada di KRS",
                )
        return ValidationResult(ok=True)


class SKSValidator(Validator):
    """Memastikan total SKS tidak melampaui batas MAX_SKS (tepat MAX_SKS masih valid)."""

    is_krs_level: bool = True

    def __init__(self, max_sks: int = MAX_SKS) -> None:
        super().__init__()
        self._max_sks = max_sks

    def _check(self, ctx: KRSContext) -> ValidationResult:
        total_sks = sum(mk.sks for mk in ctx.existing) + ctx.new_course.sks
        if total_sks > self._max_sks:
            return ValidationResult(
                ok=False,
                message=f"Total SKS {total_sks} melebihi batas {self._max_sks}",
            )
        return ValidationResult(ok=True)


class PrerequisiteValidator(Validator):
    """Memastikan seluruh prasyarat mata kuliah baru telah lulus sebelum semester berjalan."""

    def prepare_batch(
        self,
        db: Session,
        nim: str,
        semester: str,
        courses: list[MataKuliah],
    ) -> dict[str, list[str]]:
        return prasyarat_belum_lulus_batch(
            db=db,
            nim=nim,
            semester_aktif=semester,
            kode_mk_list=[mk.kode_mk for mk in courses],
        )

    def _check(self, ctx: KRSContext) -> ValidationResult:
        batch_cache = ctx.batch_data.get(type(self))
        if batch_cache is not None:
            belum_lulus = batch_cache.get(ctx.new_course.kode_mk, [])
        elif ctx.unmet_prerequisites_cache is not None:
            belum_lulus = ctx.unmet_prerequisites_cache.get(ctx.new_course.kode_mk, [])
        else:
            belum_lulus = prasyarat_belum_lulus(
                db=ctx.db,
                nim=ctx.nim,
                semester_aktif=ctx.semester,
                kode_mk=ctx.new_course.kode_mk,
            )
        if belum_lulus:
            daftar_mk = ", ".join(belum_lulus)
            return ValidationResult(
                ok=False,
                message=f"Prasyarat tidak terpenuhi: {daftar_mk}",
            )
        return ValidationResult(ok=True)


class ConflictValidator(Validator):
    """Memeriksa bentrok jadwal menggunakan irisan interval ketat.

    Dua jadwal bentrok jika dan hanya jika:
        hari sama AND mulai_1 < selesai_2 AND mulai_2 < selesai_1
    Jadwal yang bersambung persis (mis. selesai 11:30 dan mulai 11:30) TIDAK bentrok.
    """

    @staticmethod
    def _is_overlapping(mk_a: MataKuliah, mk_b: MataKuliah) -> bool:
        return (
            mk_a.hari == mk_b.hari
            and mk_a.jam_mulai < mk_b.jam_selesai
            and mk_b.jam_mulai < mk_a.jam_selesai
        )

    @staticmethod
    def _format_conflict(new_mk: MataKuliah, existing_mk: MataKuliah) -> ValidationResult:
        nama_hari = NAMA_HARI.get(new_mk.hari, f"Hari {new_mk.hari}")
        return ValidationResult(
            ok=False,
            message=(
                f"Jadwal bentrok pada hari {nama_hari}: "
                f"{new_mk.nama} ({new_mk.jam_mulai:%H:%M}-{new_mk.jam_selesai:%H:%M}) "
                f"bertabrakan dengan {existing_mk.nama} "
                f"({existing_mk.jam_mulai:%H:%M}-{existing_mk.jam_selesai:%H:%M})"
            ),
        )

    def _check(self, ctx: KRSContext) -> ValidationResult:
        new_mk = ctx.new_course
        for mk in ctx.existing:
            if self._is_overlapping(mk, new_mk):
                return self._format_conflict(new_mk, mk)
        return ValidationResult(ok=True)

    def check_all(self, ctx: KRSContext) -> list[ValidationResult]:
        """Mengumpulkan SELURUH bentrok jadwal (tidak berhenti pada tabrakan pertama)."""
        new_mk = ctx.new_course
        return [
            self._format_conflict(new_mk, mk)
            for mk in ctx.existing
            if self._is_overlapping(mk, new_mk)
        ]


def build_chain(validators: list[Validator]) -> Validator:
    """Merangkai daftar validator secara berurutan dan mengembalikan validator pertama.

    Menolak daftar kosong atau instance duplikat (pencegah siklus) dan mereset
    ``_next`` pada validator terakhir agar aman jika instance dipakai ulang.
    """
    if not validators:
        raise ValueError("Daftar validator tidak boleh kosong")

    seen_ids: set[int] = set()
    for v in validators:
        obj_id = id(v)
        if obj_id in seen_ids:
            raise ValueError(
                "Daftar validator mengandung instance duplikat yang dapat membentuk siklus"
            )
        seen_ids.add(obj_id)

    current = validators[0]
    for nxt in validators[1:]:
        current = current.set_next(nxt)
    # Pastikan ujung rantai selalu bersih dari tautan rantai sebelumnya
    validators[-1]._next = None
    return validators[0]


def create_default_krs_validators() -> list[Validator]:
    """Mengembalikan urutan standar validator KRS.

    Alasan urutan:
    1. DuplicateValidator  : Pemeriksaan in-memory paling murah (0 query DB); menolak
                             input mata kuliah ganda seketika sebelum menghitung SKS.
    2. SKSValidator        : Penjumlahan integer in-memory (0 query DB); memotong proses
                             lebih awal jika kuota MAX_SKS terlampaui tanpa menyentuh DB.
    3. PrerequisiteValidator: Satu query DB tunggal (NOT EXISTS); memverifikasi kelayakan
                             akademik prasyarat setelah syarat dasar in-memory lolos.
    4. ConflictValidator   : Pemeriksaan irisan interval jadwal in-memory (0 query DB);
                             ditempatkan terakhir agar pelanggaran akademik (prasyarat)
                             dilaporkan sebelum persoalan teknis slot waktu jadwal.
    """
    return [
        DuplicateValidator(),
        SKSValidator(),
        PrerequisiteValidator(),
        ConflictValidator(),
    ]
