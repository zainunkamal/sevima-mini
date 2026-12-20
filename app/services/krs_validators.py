"""Validasi penambahan mata kuliah ke KRS menggunakan pola Chain of Responsibility.

Modul ini murni domain logic (tanpa dependency ke FastAPI/HTTP) dan bekerja
secara fail-fast (berhenti pada kegagalan pertama) serta bebas N+1 query.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from sqlalchemy.orm import Session

from app.models.krs import MataKuliah
from app.services.krs_queries import prasyarat_belum_lulus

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
    # agar mode collect-all (validate_krs) tetap bebas N+1 query.
    unmet_prerequisites_cache: Optional[dict[str, list[str]]] = None


class Validator(ABC):
    """Base handler Chain of Responsibility (Template Method untuk alur fail-fast)."""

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

    def _check(self, ctx: KRSContext) -> ValidationResult:
        if ctx.unmet_prerequisites_cache is not None:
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

    def _check(self, ctx: KRSContext) -> ValidationResult:
        new_mk = ctx.new_course
        for mk in ctx.existing:
            if (
                mk.hari == new_mk.hari
                and mk.jam_mulai < new_mk.jam_selesai
                and new_mk.jam_mulai < mk.jam_selesai
            ):
                nama_hari = NAMA_HARI.get(new_mk.hari, f"Hari {new_mk.hari}")
                return ValidationResult(
                    ok=False,
                    message=(
                        f"Jadwal bentrok pada hari {nama_hari}: "
                        f"{new_mk.nama} ({new_mk.jam_mulai:%H:%M}-{new_mk.jam_selesai:%H:%M}) "
                        f"bertabrakan dengan {mk.nama} ({mk.jam_mulai:%H:%M}-{mk.jam_selesai:%H:%M})"
                    ),
                )
        return ValidationResult(ok=True)


def build_chain(validators: list[Validator]) -> Validator:
    """Merangkai daftar validator secara berurutan dan mengembalikan validator pertama."""
    if not validators:
        raise ValueError("Daftar validator tidak boleh kosong")

    current = validators[0]
    for nxt in validators[1:]:
        current = current.set_next(nxt)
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
