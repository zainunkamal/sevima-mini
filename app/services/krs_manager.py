"""Layanan domain pengelolaan KRS (KRSManager) beserta custom domain exceptions.

Pola transaksi mengikuti standar Minggu 4:
- Pessimistic row lock (SELECT ... FOR UPDATE) pada baris header KRS.
- Satu transaksi atomik (validasi + mutasi + commit sekali di akhir).
- Murni domain layer tanpa dependency ke FastAPI maupun HTTPException.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.krs import KRS, KRSDetail, KRSStatus, MataKuliah
from app.models.pmb import CalonMahasiswa
from app.services.krs_queries import prasyarat_belum_lulus_batch
from app.services.krs_validators import (
    KRSContext,
    PrerequisiteValidator,
    Validator,
    build_chain,
    create_default_krs_validators,
)

# Status KRS yang mengizinkan penambahan/penghapusan mata kuliah.
EDITABLE_KRS_STATUSES: frozenset[KRSStatus] = frozenset(
    {KRSStatus.DRAFT, KRSStatus.REVISION}
)


class KRSError(Exception):
    """Base exception untuk seluruh kesalahan domain KRS."""


class KRSNotFoundError(KRSError):
    """Dilempar ketika mahasiswa (NIM) atau entitas KRS tidak ditemukan."""


class KRSStatusError(KRSError):
    """Dilempar ketika operasi tidak diizinkan pada status KRS saat ini."""


class KRSValidationError(KRSError):
    """Dilempar ketika penambahan mata kuliah melanggar aturan validasi KRS."""


class CourseNotFoundError(KRSError):
    """Dilempar ketika mata kuliah tidak ditemukan di katalog atau di dalam KRS."""


class KRSManager:
    """Orkestrator domain pengelolaan isi KRS dengan penguncian baris & transaksi tunggal."""

    def __init__(
        self,
        db: Session,
        validators: list[Validator] | None = None,
    ) -> None:
        self.db = db
        self._validators: list[Validator] = (
            list(validators)
            if validators is not None
            else create_default_krs_validators()
        )
        self._chain: Validator = build_chain(self._validators)

    def _pastikan_mahasiswa_ber_nim(self, nim: str) -> None:
        """Memastikan NIM valid dan terdaftar pada tabel calon_mahasiswa."""
        if not nim or not nim.strip():
            raise KRSNotFoundError("NIM mahasiswa tidak valid atau belum diterbitkan.")

        mahasiswa_id = self.db.scalar(
            select(CalonMahasiswa.id).where(
                CalonMahasiswa.nim.is_not(None),
                CalonMahasiswa.nim == nim,
            )
        )
        if mahasiswa_id is None:
            raise KRSNotFoundError(
                f"Mahasiswa dengan NIM '{nim}' tidak ditemukan atau belum memiliki NIM."
            )

    def _krs_terkunci(
        self,
        nim: str,
        semester: str,
        *,
        create_if_missing: bool = True,
    ) -> KRS:
        """Mengunci baris KRS untuk (nim, semester) dengan SELECT ... FOR UPDATE.

        Jika baris KRS belum ada dan ``create_if_missing=True``, KRS baru berstatus
        ``draft`` akan dibuat dan di-flush dalam transaksi aktif. Jika terjadi race
        condition pembuatan KRS bersamaan (IntegrityError pada UNIQUE (nim, semester)),
        transaksi di-rollback lalu baris KRS diambil ulang dengan ``with_for_update()``.
        """
        self._pastikan_mahasiswa_ber_nim(nim)

        stmt_krs = (
            select(KRS)
            .where(KRS.nim == nim, KRS.semester == semester)
            .with_for_update()
        )
        krs = self.db.scalar(stmt_krs)
        if krs is not None:
            return krs

        if not create_if_missing:
            raise KRSNotFoundError(
                f"KRS untuk NIM '{nim}' pada semester '{semester}' tidak ditemukan."
            )

        try:
            krs_baru = KRS(nim=nim, semester=semester, status=KRSStatus.DRAFT)
            self.db.add(krs_baru)
            self.db.flush()
            # Ambil ulang dengan FOR UPDATE agar baris baru resmi terkunci di transaksi ini
            locked_krs = self.db.scalar(stmt_krs)
            return locked_krs if locked_krs is not None else krs_baru
        except IntegrityError:
            # Race condition: transaksi konkuren lain baru saja menyisipkan KRS yang sama
            self.db.rollback()
            krs = self.db.scalar(stmt_krs)
            if krs is None:
                raise KRSNotFoundError(
                    f"Gagal mengunci KRS untuk NIM '{nim}' semester '{semester}' "
                    "setelah konflik pembuatan bersamaan."
                )
            return krs

    @staticmethod
    def _pastikan_status_dapat_diubah(krs: KRS) -> None:
        """Menolak mutasi jika status KRS bukan 'draft' atau 'revision'."""
        if krs.status not in EDITABLE_KRS_STATUSES:
            status_str = (
                krs.status.value if hasattr(krs.status, "value") else str(krs.status)
            )
            raise KRSStatusError(
                f"KRS berstatus '{status_str}' tidak dapat diubah; "
                "perubahan hanya diizinkan pada status 'draft' atau 'revision'."
            )

    def _ambil_mk_dalam_krs(self, krs_id: int) -> list[MataKuliah]:
        """Mengambil seluruh objek MataKuliah pada KRS dalam satu query JOIN (bebas N+1)."""
        stmt = (
            select(MataKuliah)
            .join(KRSDetail, KRSDetail.kode_mk == MataKuliah.kode_mk)
            .where(KRSDetail.krs_id == krs_id)
            .order_by(MataKuliah.kode_mk.asc())
        )
        return list(self.db.scalars(stmt).all())

    def add_course(self, nim: str, semester: str, kode_mk: str) -> KRSDetail:
        """Menambahkan satu mata kuliah ke KRS dalam satu transaksi atomik.

        Alur: kunci KRS -> cek status draft/revision -> ambil MataKuliah ->
        jalankan rantai validator (fail-fast) -> insert KRSDetail -> commit sekali.
        """
        krs = self._krs_terkunci(nim, semester, create_if_missing=True)

        try:
            self._pastikan_status_dapat_diubah(krs)

            new_course = self.db.get(MataKuliah, kode_mk)
            if new_course is None:
                raise CourseNotFoundError(
                    f"Mata kuliah dengan kode '{kode_mk}' tidak ditemukan."
                )

            existing_courses = self._ambil_mk_dalam_krs(krs.id)

            ctx = KRSContext(
                nim=nim,
                semester=semester,
                existing=existing_courses,
                new_course=new_course,
                db=self.db,
            )
            result = self._chain.validate(ctx)
            if not result.ok:
                raise KRSValidationError(result.message)

            detail = KRSDetail(krs_id=krs.id, kode_mk=new_course.kode_mk)
            self.db.add(detail)
            self.db.commit()
            loaded_detail = self.db.scalar(
                select(KRSDetail)
                .options(joinedload(KRSDetail.mata_kuliah))
                .where(KRSDetail.id == detail.id)
            )
            return loaded_detail if loaded_detail is not None else detail
        except IntegrityError as exc:
            # Jaring pengaman database untuk UNIQUE (krs_id, kode_mk)
            self.db.rollback()
            raise KRSValidationError(
                f"Mata kuliah {new_course.nama} ({new_course.kode_mk}) sudah ada di KRS"
            ) from exc
        except KRSError:
            # Lepas lock dan batalkan flush KRS baru (jika ada) saat validasi/penjaga gagal
            self.db.rollback()
            raise

    def remove_course(self, nim: str, semester: str, kode_mk: str) -> None:
        """Menghapus satu mata kuliah dari KRS dalam satu transaksi atomik."""
        krs = self._krs_terkunci(nim, semester, create_if_missing=False)

        try:
            self._pastikan_status_dapat_diubah(krs)

            detail = self.db.scalar(
                select(KRSDetail).where(
                    KRSDetail.krs_id == krs.id,
                    KRSDetail.kode_mk == kode_mk,
                )
            )
            if detail is None:
                raise CourseNotFoundError(
                    f"Mata kuliah '{kode_mk}' tidak ditemukan pada KRS semester '{semester}'."
                )

            self.db.delete(detail)
            self.db.commit()
        except KRSError:
            self.db.rollback()
            raise

    def validate_krs(self, nim: str, semester: str) -> list[dict]:
        """Memvalidasi seluruh mata kuliah pada KRS dalam mode collect-all (sebelum submit).

        Tidak berhenti pada kegagalan pertama: memanggil ``_check`` tiap validator
        untuk setiap mata kuliah dan mengumpulkan seluruh kesalahan terurut per
        ``kode_mk``. Bebas N+1 karena seluruh ``MataKuliah`` dan prasyarat belum lulus
        diambil sekaligus sebelum perulangan.
        """
        self._pastikan_mahasiswa_ber_nim(nim)

        krs = self.db.scalar(
            select(KRS).where(KRS.nim == nim, KRS.semester == semester)
        )
        if krs is None:
            raise KRSNotFoundError(
                f"KRS untuk NIM '{nim}' pada semester '{semester}' tidak ditemukan."
            )

        courses = self._ambil_mk_dalam_krs(krs.id)
        if not courses:
            return []

        # Preload seluruh prasyarat belum lulus dalam 1 batch query (hindari N+1)
        butuh_prasyarat = any(
            isinstance(v, PrerequisiteValidator) for v in self._validators
        )
        unmet_cache = (
            prasyarat_belum_lulus_batch(
                db=self.db,
                nim=nim,
                semester_aktif=semester,
                kode_mk_list=[mk.kode_mk for mk in courses],
            )
            if butuh_prasyarat
            else None
        )

        errors: list[dict] = []
        for idx, mk in enumerate(courses):
            others = [c for j, c in enumerate(courses) if j != idx]
            ctx = KRSContext(
                nim=nim,
                semester=semester,
                existing=others,
                new_course=mk,
                db=self.db,
                unmet_prerequisites_cache=unmet_cache,
            )
            for validator in self._validators:
                result = validator._check(ctx)
                if not result.ok:
                    errors.append(
                        {
                            "kode_mk": mk.kode_mk,
                            "nama_mk": mk.nama,
                            "validator": type(validator).__name__,
                            "message": result.message,
                        }
                    )

        return errors

    def get_krs(self, nim: str, semester: str) -> KRS:
        """Mengambil data KRS beserta seluruh detail dan mata kuliah secara eager (bebas N+1)."""
        self._pastikan_mahasiswa_ber_nim(nim)

        stmt = (
            select(KRS)
            .options(selectinload(KRS.details).joinedload(KRSDetail.mata_kuliah))
            .where(KRS.nim == nim, KRS.semester == semester)
        )
        krs = self.db.scalar(stmt)
        if krs is None:
            raise KRSNotFoundError(
                f"KRS untuk NIM '{nim}' pada semester '{semester}' tidak ditemukan."
            )
        return krs
