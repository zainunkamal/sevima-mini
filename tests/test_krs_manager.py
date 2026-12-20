"""Suite pengujian pytest (pola AAA) untuk KRSManager di app/services/krs_manager.py."""

import ast
from datetime import time
from pathlib import Path
from unittest.mock import patch

import pytest
from sqlalchemy import event, select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.models.krs import KRS, KRSDetail, KRSStatus, MataKuliah, SkalaNilai
from app.models.pmb import CalonMahasiswa, StatusPMB
from app.services.krs_manager import (
    CourseNotFoundError,
    KRSError,
    KRSManager,
    KRSNotFoundError,
    KRSStatusError,
    KRSValidationError,
)
from app.services.krs_validators import KRSContext, ValidationResult, Validator


def buat_mk(
    kode_mk: str,
    nama: str,
    sks: int = 3,
    hari: int = 1,
    jam_mulai: time = time(8, 0),
    jam_selesai: time = time(10, 30),
) -> MataKuliah:
    return MataKuliah(
        kode_mk=kode_mk,
        nama=nama,
        sks=sks,
        hari=hari,
        jam_mulai=jam_mulai,
        jam_selesai=jam_selesai,
    )


@pytest.fixture
def skala_nilai(db: Session) -> list[SkalaNilai]:
    items = [
        SkalaNilai(huruf="A", bobot=4),
        SkalaNilai(huruf="B", bobot=3),
        SkalaNilai(huruf="C", bobot=2),
        SkalaNilai(huruf="D", bobot=1),
        SkalaNilai(huruf="E", bobot=0),
    ]
    db.add_all(items)
    db.commit()
    return items


@pytest.fixture
def mahasiswa_budi(db: Session, prodi_ti) -> CalonMahasiswa:
    budi = CalonMahasiswa(
        nama_lengkap="Budi Santoso",
        email="budi.manager@example.com",
        phone="081234567890",
        program_studi_id=prodi_ti.id,
        status=StatusPMB.APPROVED,
        nim="20240010001",
    )
    db.add(budi)
    db.commit()
    db.refresh(budi)
    return budi


@pytest.fixture
def katalog_mk(db: Session) -> dict[str, MataKuliah]:
    algoritma = buat_mk("IF101", "Algoritma", 3, 1, time(8, 0), time(10, 30))
    struktur_data = buat_mk("IF201", "Struktur Data", 3, 2, time(8, 0), time(10, 30))
    kalkulus_1 = buat_mk("MT101", "Kalkulus 1", 3, 1, time(13, 0), time(15, 30))
    kalkulus_2 = buat_mk("MT201", "Kalkulus 2", 3, 3, time(13, 0), time(15, 30))
    basis_data = buat_mk("IF202", "Basis Data", 3, 4, time(10, 0), time(12, 30))
    jaringan = buat_mk("IF203", "Jaringan Komputer", 3, 2, time(9, 0), time(11, 0))  # bentrok IF201
    statistika = buat_mk("MT202", "Statistika", 2, 5, time(8, 0), time(9, 40))

    db.add_all([algoritma, struktur_data, kalkulus_1, kalkulus_2, basis_data, jaringan, statistika])
    db.flush()

    struktur_data.prasyarat.append(algoritma)
    kalkulus_2.prasyarat.append(kalkulus_1)
    db.commit()

    return {
        "IF101": algoritma,
        "IF201": struktur_data,
        "MT101": kalkulus_1,
        "MT201": kalkulus_2,
        "IF202": basis_data,
        "IF203": jaringan,
        "MT202": statistika,
    }


# ==============================================================================
# 1. Batasan Arsitektur & Dependency Injection
# ==============================================================================


def test_krs_manager_bebas_fastapi_dan_tidak_ubah_status_langsung() -> None:
    """KRSManager tidak boleh mengimpor FastAPI/HTTPException dan tidak boleh mengubah `.status` langsung."""
    # Arrange
    source = Path("app/services/krs_manager.py").read_text(encoding="utf-8")
    tree = ast.parse(source)

    # Act & Assert: tidak ada import fastapi / HTTPException maupun assignment langsung ke `.status`
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert "fastapi" not in alias.name.lower()
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert "fastapi" not in node.module.lower()
            for alias in node.names:
                assert alias.name != "HTTPException"
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Attribute):
                    assert target.attr != "status", "Perubahan status wajib lewat krs.transition()"
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Attribute):
            assert node.target.attr != "status", "Perubahan status wajib lewat krs.transition()"

    assert hasattr(KRSManager, "submit_krs")
    assert hasattr(KRSManager, "approve_krs")
    assert hasattr(KRSManager, "revise_krs")


def test_dependency_injection_custom_validator(
    db: Session,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """Konstruktor mendukung injeksi validator kustom."""
    # Arrange
    class AlwaysRejectValidator(Validator):
        def _check(self, ctx: KRSContext) -> ValidationResult:
            return ValidationResult(ok=False, message="Ditolak aturan kustom")

    manager = KRSManager(db=db, validators=[AlwaysRejectValidator()])

    # Act & Assert
    with pytest.raises(KRSValidationError, match="Ditolak aturan kustom"):
        manager.add_course(mahasiswa_budi.nim, "20251", "IF101")


# ==============================================================================
# 2. _krs_terkunci & Penanganan Race Condition
# ==============================================================================


def test_krs_terkunci_menolak_mahasiswa_tanpa_nim_atau_tidak_ditemukan(
    db: Session,
    prodi_ti,
) -> None:
    """Menolak NIM kosong, NIM fiktif, maupun calon mahasiswa yang belum memiliki NIM."""
    # Arrange: buat calon mahasiswa pending dengan nim=None
    calon_tanpa_nim = CalonMahasiswa(
        nama_lengkap="Andi Pending",
        email="andi.pending@example.com",
        phone="081299998888",
        program_studi_id=prodi_ti.id,
        status=StatusPMB.PENDING,
        nim=None,
    )
    db.add(calon_tanpa_nim)
    db.commit()
    manager = KRSManager(db)

    # Act & Assert
    with pytest.raises(KRSNotFoundError):
        manager._krs_terkunci("", "20251")
    with pytest.raises(KRSNotFoundError):
        manager._krs_terkunci("99999999999", "20251")


def test_krs_terkunci_tangani_race_condition_pembuatan_bersamaan(
    db: Session,
    mahasiswa_budi: CalonMahasiswa,
) -> None:
    """Atomic UPSERT + fallback IntegrityError pada _krs_terkunci aman terhadap pembuatan KRS paralel."""
    # Arrange: KRS sudah lebih dulu dibuat oleh worker lain
    existing_krs = KRS(nim=mahasiswa_budi.nim, semester="20251", status=KRSStatus.DRAFT)
    db.add(existing_krs)
    db.commit()

    manager = KRSManager(db)

    # Act 1: Atomic UPSERT (ON CONFLICT DO NOTHING) tidak error & mengembalikan KRS yang sama
    locked_atomic = manager._krs_terkunci(mahasiswa_budi.nim, "20251")
    assert locked_atomic.id == existing_krs.id

    # Act 2: Simulasi fallback IntegrityError (dialek non-UPSERT) -> rollback -> SELECT FOR UPDATE
    dup_err = IntegrityError("INSERT", {}, Exception("UNIQUE constraint failed: krs.nim, krs.semester"))
    with patch.object(manager, "_inisialisasi_krs_atomik", side_effect=dup_err), \
         patch.object(db, "rollback", wraps=db.rollback) as spy_rollback:
        locked_fallback = manager._krs_terkunci(mahasiswa_budi.nim, "20251")

    # Assert
    assert spy_rollback.call_count == 1
    assert locked_fallback.id == existing_krs.id
    assert locked_fallback.nim == mahasiswa_budi.nim
    assert locked_fallback.semester == "20251"


# ==============================================================================
# 3. add_course (Transaksi Atomik, Penjaga Status, Validasi, Safety Net)
# ==============================================================================


def test_add_course_sukses_membuat_krs_draft_dan_commit_sekali(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """add_course membuat KRS draft otomatis, menambahkan detail, dan commit tepat sekali."""
    # Arrange
    manager = KRSManager(db)

    # Act
    with patch.object(db, "commit", wraps=db.commit) as spy_commit:
        detail = manager.add_course(mahasiswa_budi.nim, "20251", "IF101")

    # Assert
    assert spy_commit.call_count == 1
    assert detail.id is not None
    assert detail.kode_mk == "IF101"
    krs = db.scalar(select(KRS).where(KRS.nim == mahasiswa_budi.nim, KRS.semester == "20251"))
    assert krs is not None
    assert krs.status == KRSStatus.DRAFT


@pytest.mark.parametrize("status_ditolak", [KRSStatus.SUBMITTED, KRSStatus.APPROVED])
def test_add_course_ditolak_jika_status_bukan_draft_atau_revision(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
    status_ditolak: KRSStatus,
) -> None:
    """KRS berstatus submitted/approved tidak boleh ditambah mata kuliah."""
    # Arrange
    krs = KRS(nim=mahasiswa_budi.nim, semester="20251", status=status_ditolak)
    db.add(krs)
    db.commit()
    manager = KRSManager(db)

    # Act & Assert
    with pytest.raises(KRSStatusError):
        manager.add_course(mahasiswa_budi.nim, "20251", "IF101")


def test_add_course_diizinkan_pada_status_revision(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """KRS berstatus revision tetap boleh ditambah mata kuliah."""
    # Arrange
    krs = KRS(nim=mahasiswa_budi.nim, semester="20251", status=KRSStatus.REVISION)
    db.add(krs)
    db.commit()
    manager = KRSManager(db)

    # Act
    detail = manager.add_course(mahasiswa_budi.nim, "20251", "IF101")

    # Assert
    assert detail.kode_mk == "IF101"


def test_add_course_mk_tidak_ditemukan_rollback_tanpa_krs_yatim(
    db: Session,
    mahasiswa_budi: CalonMahasiswa,
) -> None:
    """Jika kode_mk tidak ditemukan, raise CourseNotFoundError dan rollback KRS baru."""
    # Arrange
    manager = KRSManager(db)

    # Act & Assert
    with pytest.raises(CourseNotFoundError):
        manager.add_course(mahasiswa_budi.nim, "20251", "TIDAKADA")

    assert db.scalar(select(KRS).where(KRS.nim == mahasiswa_budi.nim)) is None


def test_add_course_gagal_validasi_prasyarat_dan_duplikat(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """add_course melempar KRSValidationError jika prasyarat belum lulus atau MK duplikat."""
    # Arrange
    manager = KRSManager(db)

    # Act & Assert 1: Struktur Data gagal karena belum lulus Algoritma
    with pytest.raises(KRSValidationError, match="Algoritma"):
        manager.add_course(mahasiswa_budi.nim, "20251", "IF201")

    # Act & Assert 2: Tambah Algoritma sukses, tambah lagi gagal duplikat
    manager.add_course(mahasiswa_budi.nim, "20251", "IF101")
    with pytest.raises(KRSValidationError, match="sudah ada di KRS"):
        manager.add_course(mahasiswa_budi.nim, "20251", "IF101")


def test_add_course_safety_net_integrity_error_diubah_ke_krs_validation_error(
    db: Session,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """IntegrityError saat commit (jaring pengaman UNIQUE) di-rollback dan jadi KRSValidationError."""
    # Arrange: bypass validator agar IntegrityError terjadi saat commit
    class PassAllValidator(Validator):
        def _check(self, ctx: KRSContext) -> ValidationResult:
            return ValidationResult(ok=True)

    manager = KRSManager(db, validators=[PassAllValidator()])
    manager.add_course(mahasiswa_budi.nim, "20251", "IF101")

    # Act & Assert: tambah IF101 lagi -> menghantam UNIQUE (krs_id, kode_mk) -> KRSValidationError
    with patch.object(db, "rollback", wraps=db.rollback) as spy_rollback:
        with pytest.raises(KRSValidationError, match="sudah ada di KRS"):
            manager.add_course(mahasiswa_budi.nim, "20251", "IF101")
        assert spy_rollback.call_count >= 1


# ==============================================================================
# 4. remove_course
# ==============================================================================


def test_remove_course_sukses_hapus_detail_dan_commit_sekali(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """remove_course menghapus KRSDetail pada status draft dan commit sekali."""
    # Arrange
    manager = KRSManager(db)
    manager.add_course(mahasiswa_budi.nim, "20251", "IF101")

    # Act
    with patch.object(db, "commit", wraps=db.commit) as spy_commit:
        manager.remove_course(mahasiswa_budi.nim, "20251", "IF101")

    # Assert
    assert spy_commit.call_count == 1
    assert db.scalar(select(KRSDetail).where(KRSDetail.kode_mk == "IF101")) is None


def test_remove_course_error_jika_krs_atau_mk_tidak_ada_atau_status_terkunci(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """remove_course melempar KRSNotFoundError, CourseNotFoundError, dan KRSStatusError sesuai kondisi."""
    # Arrange
    manager = KRSManager(db)

    # Act & Assert 1: KRS belum ada -> KRSNotFoundError (dan tidak membuat KRS baru)
    with pytest.raises(KRSNotFoundError):
        manager.remove_course(mahasiswa_budi.nim, "20251", "IF101")
    assert db.scalar(select(KRS).where(KRS.nim == mahasiswa_budi.nim)) is None

    # Act & Assert 2: KRS ada, tetapi kode_mk tidak ada di dalamnya -> CourseNotFoundError
    manager.add_course(mahasiswa_budi.nim, "20251", "IF101")
    with pytest.raises(CourseNotFoundError):
        manager.remove_course(mahasiswa_budi.nim, "20251", "MT101")

    # Act & Assert 3: Status berubah menjadi submitted -> KRSStatusError
    krs = db.scalar(select(KRS).where(KRS.nim == mahasiswa_budi.nim, KRS.semester == "20251"))
    krs.transition(KRSStatus.SUBMITTED, "mahasiswa")
    db.commit()
    with pytest.raises(KRSStatusError):
        manager.remove_course(mahasiswa_budi.nim, "20251", "IF101")


# ==============================================================================
# 5. validate_krs (Mode Collect-All & Bebas N+1 Query)
# ==============================================================================


def test_validate_krs_collect_all_kumpulkan_semua_error_terurut_dan_bebas_n_plus_1(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """validate_krs mengumpulkan seluruh error lintas validator/MK tanpa berhenti di error pertama dan bebas N+1."""
    # Arrange: sisipkan langsung KRS bermasalah dengan 3 MK:
    # - IF201 (Struktur Data): belum lulus prasyarat Algoritma DAN bentrok jadwal Selasa dengan IF203
    # - IF203 (Jaringan Komputer): bentrok jadwal Selasa dengan IF201
    # - MT201 (Kalkulus 2): belum lulus prasyarat Kalkulus 1
    krs = KRS(nim=mahasiswa_budi.nim, semester="20251", status=KRSStatus.DRAFT)
    krs.details.extend(
        [
            KRSDetail(kode_mk="MT201"),
            KRSDetail(kode_mk="IF201"),
            KRSDetail(kode_mk="IF203"),
        ]
    )
    db.add(krs)
    db.commit()

    nim_budi = mahasiswa_budi.nim
    manager = KRSManager(db)
    queries: list[str] = []

    def _track(_conn, _cursor, statement, _params, _ctx, _execmany):
        queries.append(statement)

    event.listen(db.bind, "before_cursor_execute", _track)
    try:
        # Act
        errors = manager.validate_krs(nim_budi, "20251")
    finally:
        event.remove(db.bind, "before_cursor_execute", _track)

    # Assert: semua error terkumpul (tidak fail-fast) & terurut berdasarkan kode_mk
    kode_urut = [err["kode_mk"] for err in errors]
    assert kode_urut == sorted(kode_urut)

    # IF201 wajib punya 2 error sekaligus: PrerequisiteValidator DAN ConflictValidator
    if201_errors = [err for err in errors if err["kode_mk"] == "IF201"]
    assert {err["validator"] for err in if201_errors} == {
        "PrerequisiteValidator",
        "ConflictValidator",
    }
    assert any("Algoritma" in err["message"] for err in if201_errors)
    assert any("Jaringan Komputer" in err["message"] for err in if201_errors)

    # IF203 punya error ConflictValidator dengan Struktur Data
    if203_errors = [err for err in errors if err["kode_mk"] == "IF203"]
    assert len(if203_errors) == 1
    assert if203_errors[0]["validator"] == "ConflictValidator"

    # MT201 punya error PrerequisiteValidator (Kalkulus 1)
    mt201_errors = [err for err in errors if err["kode_mk"] == "MT201"]
    assert len(mt201_errors) == 1
    assert "Kalkulus 1" in mt201_errors[0]["message"]

    # Bebas N+1: total query tepat 4 (cek mahasiswa, ambil KRS, batch MK, batch prasyarat)
    assert len(queries) == 4, f"Terindikasi N+1! Jumlah query: {len(queries)}"


def test_validate_krs_mengembalikan_list_kosong_jika_semua_valid(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """validate_krs mengembalikan [] bila seluruh mata kuliah pada KRS valid."""
    # Arrange
    manager = KRSManager(db)
    manager.add_course(mahasiswa_budi.nim, "20251", "IF101")
    manager.add_course(mahasiswa_budi.nim, "20251", "IF202")

    # Act
    errors = manager.validate_krs(mahasiswa_budi.nim, "20251")

    # Assert
    assert errors == []


def test_get_krs_mengembalikan_isi_dan_total_sks_bebas_n_plus_1(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """get_krs memuat details beserta mata_kuliah secara eager dan melempar KRSNotFoundError jika belum ada."""
    # Arrange
    manager = KRSManager(db)
    with pytest.raises(KRSNotFoundError):
        manager.get_krs(mahasiswa_budi.nim, "20251")

    manager.add_course(mahasiswa_budi.nim, "20251", "IF101")  # 3 SKS
    manager.add_course(mahasiswa_budi.nim, "20251", "MT202")  # 2 SKS

    # Act
    krs = manager.get_krs(mahasiswa_budi.nim, "20251")
    total_sks = sum(d.mata_kuliah.sks for d in krs.details)

    # Assert
    assert krs.nim == mahasiswa_budi.nim
    assert krs.semester == "20251"
    assert len(krs.details) == 2
    assert total_sks == 5


def test_add_course_retry_berhasil_saat_deadlock_mysql_1213(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """Deadlock MySQL 1213 sementara ditangani dengan rollback + retry sampai berhasil."""
    # Arrange
    manager = KRSManager(db)
    original_once = manager._add_course_once
    attempts = {"count": 0}

    def flaky_once(nim: str, semester: str, kode_mk: str):
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise OperationalError("INSERT", {}, Exception("(1213, 'Deadlock found when trying to get lock')"))
        return original_once(nim, semester, kode_mk)

    # Act
    with patch.object(manager, "_add_course_once", side_effect=flaky_once):
        detail = manager.add_course(mahasiswa_budi.nim, "20251", "IF101")

    # Assert
    assert attempts["count"] == 2
    assert detail.kode_mk == "IF101"


def test_add_course_deadlock_exhausted_raises_krs_status_error(
    db: Session,
    mahasiswa_budi: CalonMahasiswa,
) -> None:
    """Jika seluruh percobaan retry lock gagal (database is locked), lempar KRSStatusError."""
    # Arrange
    manager = KRSManager(db)
    lock_err = OperationalError("INSERT", {}, Exception("database is locked"))

    # Act & Assert
    with patch.object(manager, "_add_course_once", side_effect=lock_err):
        with pytest.raises(KRSStatusError, match="konflik kunci database"):
            manager.add_course(mahasiswa_budi.nim, "20251", "IF101")


def test_add_course_integrity_error_fk_tidak_dimasking_sebagai_duplikat(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """IntegrityError FK tidak boleh disamarkan sebagai pesan MK duplikat."""
    # Arrange
    manager = KRSManager(db)
    fk_err = IntegrityError("INSERT", {}, Exception("FOREIGN KEY constraint failed"))

    # Act & Assert
    with patch.object(db, "commit", side_effect=fk_err):
        with pytest.raises(CourseNotFoundError, match="Referensi mata kuliah"):
            manager.add_course(mahasiswa_budi.nim, "20251", "IF101")


def test_validate_krs_sks_error_dilaporkan_sekali_bukan_duplikat_per_mk(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
) -> None:
    """Pelanggaran batas SKS dilaporkan tepat 1 kali di level KRS, bukan berulang N kali."""
    # Arrange: buat 9 MK x 3 SKS = 27 SKS (> 24) tanpa bentrok & tanpa prasyarat
    mk_list = [
        buat_mk(f"TS{i:02d}", f"MK Test {i}", 3, (i % 6) + 1, time(7 + (i // 6) * 3, 0), time(9 + (i // 6) * 3, 0))
        for i in range(9)
    ]
    db.add_all(mk_list)
    db.flush()

    krs = KRS(nim=mahasiswa_budi.nim, semester="20251", status=KRSStatus.DRAFT)
    krs.details.extend([KRSDetail(kode_mk=m.kode_mk) for m in mk_list])
    db.add(krs)
    db.commit()

    manager = KRSManager(db)

    # Act
    errors = manager.validate_krs(mahasiswa_budi.nim, "20251")

    # Assert: SKSValidator muncul tepat 1 kali (bukan 9 kali)
    sks_errors = [e for e in errors if e["validator"] == "SKSValidator"]
    assert len(sks_errors) == 1
    assert sks_errors[0]["kode_mk"] == "KRS"
    assert "27" in sks_errors[0]["message"]
    assert "24" in sks_errors[0]["message"]
