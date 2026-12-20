"""Layanan domain pengelolaan KRS (KRSManager) beserta alur persetujuan (workflow).

Pola transaksi mengikuti standar Minggu 4–6:
- Atomic UPSERT sebelum SELECT ... FOR UPDATE (mencegah MySQL InnoDB Gap-Lock Deadlock 1213).
- Retry terbatas untuk konflik lock sementara (MySQL 1213/1205 & SQLite database is locked).
- Penguncian optimis (`version_id_col`) + penanganan `StaleDataError` -> `KRSLockError`.
- Satu transaksi atomik (validasi + mutasi + audit log + notifikasi + commit sekali di akhir).
- Murni domain layer tanpa dependency ke FastAPI maupun HTTPException.
"""

from __future__ import annotations

from contextvars import ContextVar
import time
from datetime import datetime, timezone
from typing import Callable, TypeVar

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy.orm.attributes import flag_modified
from sqlalchemy.orm.exc import StaleDataError

from app.models.krs import KRS, KRSDetail, KRSLog, KRSStatus, MataKuliah, Notifikasi
from app.models.pmb import CalonMahasiswa
from app.services.krs_exceptions import (
    CourseNotFoundError,
    ForbiddenError,
    KRSError,
    KRSLockError,
    KRSNotFoundError,
    KRSStatusError,
    KRSValidationError,
    TransitionError,
)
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

# Pesan standar konflik versi optimis (StaleDataError).
STALE_VERSION_MSG: str = (
    "KRS berubah oleh transaksi lain; silakan muat ulang dan coba lagi."
)

# Batas percobaan ulang untuk konflik lock sementara (deadlock / lock wait / sqlite locked).
MAX_LOCK_RETRIES: int = 3
LOCK_RETRY_BASE_DELAY_SEC: float = 0.05

T = TypeVar("T")

# ContextVar thread-safe & coroutine-safe agar submit_krs dapat meneruskan daftar MK
# hasil current-read (FOR UPDATE) ke validate_krs() tanpa state mutable di instance
# dan tanpa query ulang ke DB pada transaksi yang sama.
_PRELOADED_SUBMIT_COURSES: ContextVar[list[MataKuliah] | None] = ContextVar(
    "_PRELOADED_SUBMIT_COURSES",
    default=None,
)

__all__ = [
    "KRSError",
    "KRSValidationError",
    "ForbiddenError",
    "KRSNotFoundError",
    "CourseNotFoundError",
    "TransitionError",
    "KRSLockError",
    "KRSStatusError",
    "KRSManager",
    "EDITABLE_KRS_STATUSES",
]


class KRSManager:
    """Orkestrator domain pengelolaan isi & workflow persetujuan KRS."""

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
                        raise KRSLockError(
                            "KRS sedang diproses transaksi lain (konflik kunci database). "
                            "Silakan coba kembali."
                        ) from exc
                    raise
                time.sleep(LOCK_RETRY_BASE_DELAY_SEC * attempt)
        raise KRSLockError(
            "Gagal memperoleh kunci transaksi KRS setelah beberapa percobaan."
        )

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
        """Menolak mutasi mata kuliah dengan KRSLockError jika status bukan 'draft'/'revision'."""
        if krs.status not in EDITABLE_KRS_STATUSES:
            status_str = (
                krs.status.value if hasattr(krs.status, "value") else str(krs.status)
            )
            if krs.status == KRSStatus.SUBMITTED:
                raise KRSLockError(
                    "KRS berstatus 'submitted' sedang menunggu persetujuan dosen PA "
                    "sehingga tidak dapat diubah; minta dosen PA mengembalikan KRS ke "
                    "status 'revision' terlebih dahulu jika ingin mengubah mata kuliah."
                )
            if krs.status == KRSStatus.APPROVED:
                raise KRSLockError(
                    "KRS berstatus 'approved' sudah final dan terkunci; "
                    "perubahan mata kuliah tidak lagi diizinkan."
                )
            raise KRSLockError(
                f"KRS berstatus '{status_str}' sedang terkunci dan tidak dapat diubah; "
                "ubah mata kuliah hanya saat status 'draft' atau 'revision'."
            )

    @staticmethod
    def _sentuh_versi_krs(krs: KRS, timestamp: datetime | None = None) -> datetime:
        """Memperbarui `diubah_pada` (UTC) agar SQLAlchemy selalu menaikkan `krs.version`."""
        now = timestamp if timestamp is not None else datetime.now(timezone.utc)
        krs.diubah_pada = now
        flag_modified(krs, "diubah_pada")
        return now

    def _muat_krs_eager(self, krs_id: int, fallback: KRS) -> KRS:
        """Memuat ulang KRS beserta detail dan mata kuliah secara eager pasca-commit."""
        loaded = self.db.scalar(
            select(KRS)
            .options(selectinload(KRS.details).joinedload(KRSDetail.mata_kuliah))
            .where(KRS.id == krs_id)
        )
        return loaded if loaded is not None else fallback

    def _ambil_mk_dalam_krs(
        self,
        krs_id: int,
        *,
        current_read: bool = False,
    ) -> list[MataKuliah]:
        """Mengambil seluruh objek MataKuliah pada KRS (bebas N+1).

        Jika ``current_read=True`` (wajib pada jalur mutasi ``add_course``/``submit_krs``),
        baris ``krs_detail`` milik ``krs_id`` dibaca memakai locking read (``FOR UPDATE``)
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
        new_course: MataKuliah | None = None

        try:
            krs = self._krs_terkunci(nim, semester, create_if_missing=True)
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
            # Sentuh diubah_pada agar SQLAlchemy menaikkan krs.version setiap kali detail berubah
            self._sentuh_versi_krs(krs)
            self.db.commit()

            # Satu query eager pasca-commit (menggantikan 2 lazy load expire_on_commit)
            loaded_detail = self.db.scalar(
                select(KRSDetail)
                .options(joinedload(KRSDetail.mata_kuliah))
                .where(KRSDetail.id == detail.id)
            )
            return loaded_detail if loaded_detail is not None else detail
        except StaleDataError as exc:
            self.db.rollback()
            raise KRSLockError(STALE_VERSION_MSG) from exc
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
        except Exception:
            # Lepas lock dan batalkan inisialisasi KRS baru (jika ada) saat gagal
            self.db.rollback()
            raise

    def add_course(self, nim: str, semester: str, kode_mk: str) -> KRSDetail:
        """Menambahkan satu mata kuliah ke KRS dalam satu transaksi atomik.

        Alur: atomic UPSERT + kunci KRS -> cek status draft/revision -> ambil MataKuliah ->
        jalankan rantai validator (fail-fast) -> insert KRSDetail + sentuh diubah_pada
        (menaikkan version) -> commit sekali.
        """
        return self._run_with_lock_retry(
            lambda: self._add_course_once(nim, semester, kode_mk)
        )

    def _remove_course_once(self, nim: str, semester: str, kode_mk: str) -> None:
        try:
            krs = self._krs_terkunci(nim, semester, create_if_missing=False)
            self._pastikan_status_dapat_diubah(krs)

            # Locking read (FOR UPDATE) agar di MySQL InnoDB REPEATABLE READ selalu membaca
            # baris krs_detail committed terbaru (menghindari stale MVCC snapshot).
            detail = self.db.scalar(
                select(KRSDetail)
                .where(
                    KRSDetail.krs_id == krs.id,
                    KRSDetail.kode_mk == kode_mk,
                )
                .with_for_update()
            )
            if detail is None:
                raise CourseNotFoundError(
                    f"Mata kuliah '{kode_mk}' tidak ditemukan pada KRS semester '{semester}'."
                )

            self.db.delete(detail)
            # Sentuh diubah_pada agar SQLAlchemy menaikkan krs.version setiap kali detail berubah
            self._sentuh_versi_krs(krs)
            self.db.commit()
        except StaleDataError as exc:
            self.db.rollback()
            raise KRSLockError(STALE_VERSION_MSG) from exc
        except Exception:
            self.db.rollback()
            raise

    def remove_course(self, nim: str, semester: str, kode_mk: str) -> None:
        """Menghapus satu mata kuliah dari KRS dalam satu transaksi atomik."""
        self._run_with_lock_retry(
            lambda: self._remove_course_once(nim, semester, kode_mk)
        )

    def _submit_krs_once(
        self,
        nim: str,
        semester: str,
        requester_nim: str | None = None,
    ) -> KRS:
        try:
            # 1. Kunci baris KRS terlebih dahulu sebelum memeriksa status
            krs = self._krs_terkunci(nim, semester, create_if_missing=False)

            # 2. Fail-fast: periksa aturan transisi SEBELUM menjalankan validasi mahal
            krs.cek_transisi(KRSStatus.SUBMITTED, "mahasiswa")

            # 3. Tolak KRS kosong (gunakan current_read agar InnoDB membaca detail terbaru)
            existing_courses = self._ambil_mk_dalam_krs(krs.id, current_read=True)
            if len(existing_courses) == 0:
                raise KRSValidationError(
                    "KRS tidak dapat diajukan karena belum memiliki mata kuliah. "
                    "Tambahkan minimal satu mata kuliah sebelum mengajukan KRS."
                )

            # 4. Jalankan validate_krs (mode collect-all) memakai daftar MK hasil current-read
            #    via ContextVar (thread-safe, bebas stale snapshot, dan tanpa query ulang).
            token = _PRELOADED_SUBMIT_COURSES.set(existing_courses)
            try:
                errors = self.validate_krs(nim, semester)
            finally:
                _PRELOADED_SUBMIT_COURSES.reset(token)

            if errors:
                ringkasan = "; ".join(
                    f"[{err['kode_mk']}] {err['message']}" for err in errors
                )
                raise KRSValidationError(
                    f"KRS belum dapat diajukan karena ditemukan {len(errors)} "
                    f"kesalahan validasi: {ringkasan}"
                )

            # 5. Jalankan transisi status melalui krs.transition(...) + catat audit
            now = datetime.now(timezone.utc)
            krs.transition(KRSStatus.SUBMITTED, "mahasiswa")
            krs.submitted_at = now
            self._sentuh_versi_krs(krs, now)

            self.db.add(
                KRSLog(
                    krs_id=krs.id,
                    aksi="submit",
                    oleh=requester_nim if requester_nim is not None else nim,
                    catatan=None,
                )
            )

            # 6. Commit SEKALI di akhir transaksi
            self.db.commit()
            return self._muat_krs_eager(krs.id, krs)
        except StaleDataError as exc:
            self.db.rollback()
            raise KRSLockError(STALE_VERSION_MSG) from exc
        except Exception:
            self.db.rollback()
            raise

    def submit_krs(
        self,
        nim: str,
        semester: str,
        requester_nim: str | None = None,
    ) -> KRS:
        """Mengajukan KRS mahasiswa (draft/revision -> submitted) dalam satu transaksi atomik."""
        if requester_nim is not None and requester_nim != nim:
            raise ForbiddenError(
                "Anda bukan pemilik KRS ini; mahasiswa hanya dapat mengajukan KRS miliknya sendiri."
            )

        return self._run_with_lock_retry(
            lambda: self._submit_krs_once(nim, semester, requester_nim)
        )

    def _approve_krs_once(
        self,
        nim: str,
        semester: str,
        dosen_pa_id: str,
        version: int,
    ) -> KRS:
        try:
            # 1. Kunci baris KRS (with_for_update)
            krs = self._krs_terkunci(nim, semester, create_if_missing=False)

            # 2. Lapis 2 (Kepemilikan): pastikan dosen PA terdaftar & cocok
            if not krs.dosen_pa or krs.dosen_pa != dosen_pa_id:
                raise ForbiddenError(
                    "Anda bukan dosen PA mahasiswa ini; hanya dosen PA yang terdaftar "
                    "yang dapat menyetujui KRS."
                )

            # 3. Lapis 1 (Peran + Status): periksa legalitas transisi sebelum cek versi
            krs.cek_transisi(KRSStatus.APPROVED, "dosen_pa")

            # 4. Penguncian optimis: pastikan versi belum berubah sejak halaman dibuka
            if krs.version != version:
                raise KRSLockError(
                    "KRS telah berubah sejak halaman dibuka; silakan muat ulang sebelum menyetujui."
                )

            # 5. Eksekusi transisi wajib melalui krs.transition(...)
            now = datetime.now(timezone.utc)
            krs.transition(KRSStatus.APPROVED, "dosen_pa")
            krs.approved_at = now
            self._sentuh_versi_krs(krs, now)

            # 5. Catat KRSLog dan Notifikasi dalam transaksi yang sama (tanpa kirim email)
            self.db.add(
                KRSLog(
                    krs_id=krs.id,
                    aksi="approve",
                    oleh=dosen_pa_id,
                    catatan=None,
                )
            )
            self.db.add(
                Notifikasi(
                    nim=nim,
                    pesan=(
                        f"KRS semester {semester} Anda telah disetujui oleh dosen PA "
                        f"({dosen_pa_id})."
                    ),
                )
            )

            # 6. Commit SEKALI di akhir transaksi
            self.db.commit()
            return self._muat_krs_eager(krs.id, krs)
        except StaleDataError as exc:
            self.db.rollback()
            raise KRSLockError(STALE_VERSION_MSG) from exc
        except Exception:
            self.db.rollback()
            raise

    def approve_krs(
        self,
        nim: str,
        semester: str,
        dosen_pa_id: str,
        version: int,
    ) -> KRS:
        """Menyetujui KRS mahasiswa (submitted -> approved) oleh dosen PA terdaftar."""
        return self._run_with_lock_retry(
            lambda: self._approve_krs_once(nim, semester, dosen_pa_id, version)
        )

    def _revise_krs_once(
        self,
        nim: str,
        semester: str,
        dosen_pa_id: str,
        catatan: str,
        version: int | None = None,
    ) -> KRS:
        try:
            # 1. Kunci baris KRS (with_for_update)
            krs = self._krs_terkunci(nim, semester, create_if_missing=False)

            # 2. Lapis 2 (Kepemilikan): pastikan dosen PA terdaftar & cocok (403)
            if not krs.dosen_pa or krs.dosen_pa != dosen_pa_id:
                raise ForbiddenError(
                    "Anda bukan dosen PA mahasiswa ini; hanya dosen PA yang terdaftar "
                    "yang dapat meminta revisi KRS."
                )

            # 3. Lapis 1 (Peran + Status): periksa legalitas transisi sebelum cek versi
            krs.cek_transisi(KRSStatus.REVISION, "dosen_pa")

            # 4. Penguncian optimis: cek versi jika diberikan (409)
            if version is not None and krs.version != version:
                raise KRSLockError(
                    "KRS telah berubah sejak halaman dibuka; silakan muat ulang sebelum meminta revisi."
                )

            # 5. Validasi catatan revisi tidak boleh kosong/whitespace (400)
            catatan_bersih = catatan.strip() if isinstance(catatan, str) else ""
            if not catatan_bersih:
                raise KRSValidationError(
                    "Catatan revisi wajib diisi dan tidak boleh kosong."
                )

            # 6. Eksekusi transisi wajib melalui krs.transition(...)
            now = datetime.now(timezone.utc)
            krs.transition(KRSStatus.REVISION, "dosen_pa")
            krs.catatan_revisi = catatan_bersih
            self._sentuh_versi_krs(krs, now)

            # 6. Catat KRSLog dan Notifikasi dalam transaksi yang sama
            self.db.add(
                KRSLog(
                    krs_id=krs.id,
                    aksi="revise",
                    oleh=dosen_pa_id,
                    catatan=catatan_bersih,
                )
            )
            self.db.add(
                Notifikasi(
                    nim=nim,
                    pesan=(
                        f"KRS semester {semester} perlu direvisi sesuai arahan dosen PA "
                        f"({dosen_pa_id}): {catatan_bersih}"
                    ),
                )
            )

            # 7. Commit SEKALI di akhir transaksi
            self.db.commit()
            return self._muat_krs_eager(krs.id, krs)
        except StaleDataError as exc:
            self.db.rollback()
            raise KRSLockError(STALE_VERSION_MSG) from exc
        except Exception:
            self.db.rollback()
            raise

    def revise_krs(
        self,
        nim: str,
        semester: str,
        dosen_pa_id: str,
        catatan: str,
        version: int | None = None,
    ) -> KRS:
        """Mengembalikan KRS mahasiswa ke status revisi (submitted -> revision) dengan catatan."""
        return self._run_with_lock_retry(
            lambda: self._revise_krs_once(nim, semester, dosen_pa_id, catatan, version)
        )

    def validate_krs(self, nim: str, semester: str) -> list[dict]:
        """Memvalidasi seluruh mata kuliah pada KRS dalam mode collect-all (sebelum submit).

        - Tidak berhenti pada kegagalan pertama.
        - Memanggil hook ``prepare_batch`` tiap validator (bebas N+1 termasuk validator kustom).
        - Memanggil antarmuka publik ``check_all`` (menangkap seluruh tabrakan jadwal sekaligus).
        - Aturan agregat tingkat KRS (``is_krs_level=True``, mis. ``SKSValidator``) dievaluasi
          sekali agar tidak menimbulkan error duplikat sebanyak jumlah mata kuliah.
        """
        preloaded_courses = _PRELOADED_SUBMIT_COURSES.get()
        if preloaded_courses is not None:
            courses = preloaded_courses
        else:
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
