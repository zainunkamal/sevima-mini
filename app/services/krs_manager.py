"""Layanan domain pengelolaan KRS (KRSManager) beserta custom domain exceptions.

Pola transaksi mengikuti standar Minggu 4:
- Atomic UPSERT sebelum SELECT ... FOR UPDATE (mencegah MySQL InnoDB Gap-Lock Deadlock 1213).
- Retry terbatas untuk konflik lock sementara (MySQL 1213/1205 & SQLite database is locked).
- Satu transaksi atomik (validasi + mutasi + commit sekali di akhir).
- Murni domain layer tanpa dependency ke FastAPI maupun HTTPException.
"""

from __future__ import annotations

import time
from typing import Callable, TypeVar

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.krs import KRS, KRSDetail, KRSStatus, MataKuliah
from app.models.pmb import CalonMahasiswa
from app.services.krs_validators import (
    KRSContext,
    Validator,
    build_chain,
    create_default_krs_validators,
)

# Status KRS yang mengizinkan penambahan/penghapusan mata kuliah.
EDITABLE_KRS_STATUSES: frozenset[KRSStatus] = frozenset(
    {KRSStatus.DRAFT, KRSStatus.REVISION}
)

# Batas percobaan ulang untuk konflik lock sementara (deadlock / lock wait / sqlite locked).
MAX_LOCK_RETRIES: int = 3
LOCK_RETRY_BASE_DELAY_SEC: float = 0.05

T = TypeVar("T")


class KRSError(Exception):
    """Base exception untuk seluruh kesalahan domain KRS."""


class KRSNotFoundError(KRSError):
    """Dilempar ketika mahasiswa (NIM) atau entitas KRS tidak ditemukan."""


class KRSStatusError(KRSError):
    """Dilempar ketika operasi tidak diizinkan pada status KRS saat ini atau sedang terkunci."""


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

    @staticmethod
    def _is_transient_lock_error(exc: OperationalError) -> bool:
        """Mendeteksi error lock sementara (MySQL 1213/1205 atau SQLite locked/busy)."""
        msg = (str(exc.orig) if exc.orig else str(exc)).lower()
        return any(
            token in msg
            for token in (
                "deadlock",
                "1213",
                "lock wait timeout",
                "1205",
                "database is locked",
                "database table is locked",
            )
        )

    def _run_with_lock_retry(self, action: Callable[[], T]) -> T:
        """Menjalankan operasi bermutasi dengan retry terbatas saat terjadi deadlock/lock."""
        for attempt in range(1, MAX_LOCK_RETRIES + 1):
            try:
                return action()
            except OperationalError as exc:
                self.db.rollback()
                if not self._is_transient_lock_error(exc) or attempt >= MAX_LOCK_RETRIES:
                    if self._is_transient_lock_error(exc):
                        raise KRSStatusError(
                            "KRS sedang diproses transaksi lain (konflik kunci database). "
                            "Silakan coba kembali."
                        ) from exc
                    raise
                time.sleep(LOCK_RETRY_BASE_DELAY_SEC * attempt)
        raise KRSStatusError("Gagal memperoleh kunci transaksi KRS setelah beberapa percobaan.")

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

    def _inisialisasi_krs_atomik(self, nim: str, semester: str) -> None:
        """Memastikan baris KRS (nim, semester) ada tanpa memicu Gap-Lock Deadlock InnoDB.

        Menggunakan atomic UPSERT per dialek di dalam transaksi aktif (belum commit)
        sebelum ``SELECT ... FOR UPDATE`` sehingga InnoDB hanya mengambil Record Lock
        murni dan bukan Gap Lock pada baris kosong.
        """
        dialect_name = self.db.bind.dialect.name if self.db.bind else "sqlite"
        if dialect_name == "mysql":
            from sqlalchemy.dialects.mysql import insert as mysql_insert

            stmt_init = (
                mysql_insert(KRS)
                .values(nim=nim, semester=semester, status=KRSStatus.DRAFT.value)
                .on_duplicate_key_update(status=KRS.status)
            )
            self.db.execute(stmt_init)
        elif dialect_name == "sqlite":
            from sqlalchemy.dialects.sqlite import insert as sqlite_insert

            stmt_init = (
                sqlite_insert(KRS)
                .values(nim=nim, semester=semester, status=KRSStatus.DRAFT.value)
                .on_conflict_do_nothing(index_elements=["nim", "semester"])
            )
            self.db.execute(stmt_init)
        else:
            try:
                with self.db.begin_nested():
                    self.db.add(KRS(nim=nim, semester=semester, status=KRSStatus.DRAFT))
                    self.db.flush()
            except IntegrityError:
                pass

    def _krs_terkunci(
        self,
        nim: str,
        semester: str,
        *,
        create_if_missing: bool = True,
    ) -> KRS:
        """Mengunci baris KRS untuk (nim, semester) dengan SELECT ... FOR UPDATE.

        Jika ``create_if_missing=True``, baris KRS diinisialisasi terlebih dahulu
        lewat atomic UPSERT sebelum ``SELECT ... FOR UPDATE`` guna mencegah MySQL
        InnoDB Gap-Lock Deadlock (Error 1213). Jika tetap terjadi ``IntegrityError``
        pada dialek lain, transaksi di-rollback lalu baris dikunci ulang.
        """
        self._pastikan_mahasiswa_ber_nim(nim)

        stmt_krs = (
            select(KRS)
            .where(KRS.nim == nim, KRS.semester == semester)
            .with_for_update()
        )

        if create_if_missing:
            try:
                self._inisialisasi_krs_atomik(nim, semester)
            except IntegrityError:
                self.db.rollback()

        krs = self.db.scalar(stmt_krs)
        if krs is not None:
            return krs

        raise KRSNotFoundError(
            f"KRS untuk NIM '{nim}' pada semester '{semester}' tidak ditemukan."
        )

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

    def _ambil_mk_dalam_krs(
        self,
        krs_id: int,
        *,
        current_read: bool = False,
    ) -> list[MataKuliah]:
        """Mengambil seluruh objek MataKuliah pada KRS (bebas N+1).

        Jika ``current_read=True`` (wajib pada jalur mutasi ``add_course``), baris
        ``krs_detail`` milik ``krs_id`` dibaca memakai locking read (``FOR UPDATE``)
        agar di MySQL InnoDB ``REPEATABLE READ`` selalu membaca versi committed terbaru
        (menghindari stale MVCC snapshot / write skew), tanpa mengunci tabel master
        ``mata_kuliah`` sehingga mahasiswa lain tidak ikut terblokir.
        """
        if current_read:
            kode_mk_list = list(
                self.db.scalars(
                    select(KRSDetail.kode_mk)
                    .where(KRSDetail.krs_id == krs_id)
                    .order_by(KRSDetail.kode_mk.asc())
                    .with_for_update()
                ).all()
            )
            if not kode_mk_list:
                return []
            stmt_mk = (
                select(MataKuliah)
                .where(MataKuliah.kode_mk.in_(kode_mk_list))
                .order_by(MataKuliah.kode_mk.asc())
            )
            return list(self.db.scalars(stmt_mk).all())

        stmt = (
            select(MataKuliah)
            .join(KRSDetail, KRSDetail.kode_mk == MataKuliah.kode_mk)
            .where(KRSDetail.krs_id == krs_id)
            .order_by(MataKuliah.kode_mk.asc())
        )
        return list(self.db.scalars(stmt).all())

    def _add_course_once(self, nim: str, semester: str, kode_mk: str) -> KRSDetail:
        krs = self._krs_terkunci(nim, semester, create_if_missing=True)
        new_course: MataKuliah | None = None

        try:
            self._pastikan_status_dapat_diubah(krs)

            new_course = self.db.get(MataKuliah, kode_mk)
            if new_course is None:
                raise CourseNotFoundError(
                    f"Mata kuliah dengan kode '{kode_mk}' tidak ditemukan."
                )

            existing_courses = self._ambil_mk_dalam_krs(krs.id, current_read=True)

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

            # Satu query eager pasca-commit (menggantikan 2 lazy load expire_on_commit)
            loaded_detail = self.db.scalar(
                select(KRSDetail)
                .options(joinedload(KRSDetail.mata_kuliah))
                .where(KRSDetail.id == detail.id)
            )
            return loaded_detail if loaded_detail is not None else detail
        except IntegrityError as exc:
            self.db.rollback()
            error_info = (str(exc.orig) if exc.orig else str(exc)).lower()
            if any(k in error_info for k in ("unique", "duplicate", "uq_krs_detail_krs_mk")):
                nama_mk = new_course.nama if new_course is not None else kode_mk
                raise KRSValidationError(
                    f"Mata kuliah {nama_mk} ({kode_mk}) sudah ada di KRS"
                ) from exc
            if "foreign key" in error_info:
                raise CourseNotFoundError(
                    f"Referensi mata kuliah '{kode_mk}' atau KRS tidak valid saat penyimpanan."
                ) from exc
            raise KRSError(
                "Terjadi pelanggaran integritas data saat menyimpan mata kuliah ke KRS."
            ) from exc
        except KRSError:
            # Lepas lock dan batalkan inisialisasi KRS baru (jika ada) saat validasi/penjaga gagal
            self.db.rollback()
            raise

    def add_course(self, nim: str, semester: str, kode_mk: str) -> KRSDetail:
        """Menambahkan satu mata kuliah ke KRS dalam satu transaksi atomik.

        Alur: atomic UPSERT + kunci KRS -> cek status draft/revision -> ambil MataKuliah ->
        jalankan rantai validator (fail-fast) -> insert KRSDetail -> commit sekali.
        """
        return self._run_with_lock_retry(
            lambda: self._add_course_once(nim, semester, kode_mk)
        )

    def _remove_course_once(self, nim: str, semester: str, kode_mk: str) -> None:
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

    def remove_course(self, nim: str, semester: str, kode_mk: str) -> None:
        """Menghapus satu mata kuliah dari KRS dalam satu transaksi atomik."""
        self._run_with_lock_retry(
            lambda: self._remove_course_once(nim, semester, kode_mk)
        )

    def validate_krs(self, nim: str, semester: str) -> list[dict]:
        """Memvalidasi seluruh mata kuliah pada KRS dalam mode collect-all (sebelum submit).

        - Tidak berhenti pada kegagalan pertama.
        - Memanggil hook ``prepare_batch`` tiap validator (bebas N+1 termasuk validator kustom).
        - Memanggil antarmuka publik ``check_all`` (menangkap seluruh tabrakan jadwal sekaligus).
        - Aturan agregat tingkat KRS (``is_krs_level=True``, mis. ``SKSValidator``) dievaluasi
          sekali agar tidak menimbulkan error duplikat sebanyak jumlah mata kuliah.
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

        # Preload data batch secara polimorfik untuk setiap validator (Open/Closed Principle)
        batch_data = {}
        for validator in self._validators:
            preloaded = validator.prepare_batch(self.db, nim, semester, courses)
            if preloaded is not None:
                batch_data[type(validator)] = preloaded

        krs_level_validators = [v for v in self._validators if v.is_krs_level]
        course_validators = [v for v in self._validators if not v.is_krs_level]

        errors: list[dict] = []

        # 1. Validasi per mata kuliah (terurut per kode_mk)
        for idx, mk in enumerate(courses):
            others = [c for j, c in enumerate(courses) if j != idx]
            ctx = KRSContext(
                nim=nim,
                semester=semester,
                existing=others,
                new_course=mk,
                db=self.db,
                batch_data=batch_data,
            )
            for validator in course_validators:
                for failed in validator.check_all(ctx):
                    errors.append(
                        {
                            "kode_mk": mk.kode_mk,
                            "nama_mk": mk.nama,
                            "validator": type(validator).__name__,
                            "message": failed.message,
                        }
                    )

        # 2. Validasi agregat tingkat KRS (mis. total SKS > MAX_SKS) dievaluasi tepat sekali
        if krs_level_validators:
            krs_ctx = KRSContext(
                nim=nim,
                semester=semester,
                existing=courses[:-1],
                new_course=courses[-1],
                db=self.db,
                batch_data=batch_data,
            )
            for validator in krs_level_validators:
                for failed in validator.check_all(krs_ctx):
                    errors.append(
                        {
                            "kode_mk": "KRS",
                            "nama_mk": "Total SKS KRS",
                            "validator": type(validator).__name__,
                            "message": failed.message,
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
