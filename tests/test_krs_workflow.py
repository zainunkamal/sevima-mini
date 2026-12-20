"""Suite pengujian pytest (pola Arrange-Act-Assert) untuk workflow & API KRS Minggu 6.

Mencakup:
1. Dua tes wajib berbasis contoh dokumen tugas (prasyarat Kalkulus 2 -> Kalkulus 1 & bentrok Senin pagi).
2. Integration test KRSManager + database (submit, approve, revise, rollback atomicity, optimistic locking).
3. API test FastAPI TestClient (403 dosen lain, 409 skip state/versi basi/edit saat terkunci).
"""

from datetime import time
from unittest.mock import patch

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.krs import (
    KRS,
    KRSLog,
    KRSStatus,
    MataKuliah,
    Notifikasi,
    SkalaNilai,
)
from app.models.pmb import CalonMahasiswa, StatusPMB
from app.services.krs_exceptions import (
    KRSLockError,
    KRSValidationError,
    TransitionError,
)
from app.services.krs_manager import KRSManager


def _buat_mk(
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
        email="budi.workflow@example.com",
        phone="081234567890",
        program_studi_id=prodi_ti.id,
        status=StatusPMB.APPROVED,
        nim="20260010001",
    )
    db.add(budi)
    db.commit()
    db.refresh(budi)
    return budi


@pytest.fixture
def katalog_mk(db: Session) -> dict[str, MataKuliah]:
    algoritma = _buat_mk("IF101", "Algoritma", 3, 1, time(8, 0), time(10, 30))
    pemdas = _buat_mk("IF102", "Pemrograman Dasar", 3, 1, time(9, 0), time(11, 30))
    kalkulus_1 = _buat_mk("MT101", "Kalkulus 1", 3, 1, time(13, 0), time(15, 30))
    kalkulus_2 = _buat_mk("MT201", "Kalkulus 2", 3, 3, time(13, 0), time(15, 30))
    basis_data = _buat_mk("IF202", "Basis Data", 3, 4, time(10, 0), time(12, 30))

    db.add_all([algoritma, pemdas, kalkulus_1, kalkulus_2, basis_data])
    db.flush()

    # Kalkulus 2 mensyaratkan lulus Kalkulus 1
    kalkulus_2.prasyarat.append(kalkulus_1)
    db.commit()

    return {
        "IF101": algoritma,
        "IF102": pemdas,
        "MT101": kalkulus_1,
        "MT201": kalkulus_2,
        "IF202": basis_data,
    }


def _buat_krs_draft(
    db: Session,
    nim: str,
    semester: str = "20251",
    dosen_pa: str | None = "DOSEN001",
) -> KRS:
    krs = KRS(
        nim=nim,
        semester=semester,
        status=KRSStatus.DRAFT,
        dosen_pa=dosen_pa,
    )
    db.add(krs)
    db.commit()
    db.refresh(krs)
    return krs


# ==============================================================================
# 1. Dua Tes Berbasis Contoh Wajib dari Dokumen Tugas
# ==============================================================================


def test_tambah_kalkulus_2_tanpa_lulus_kalkulus_1_gagal_dengan_pesan_prasyarat(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """Menambah Kalkulus 2 (MT201) tanpa lulus Kalkulus 1 (MT101) ditolak dengan pesan spesifik."""
    # Arrange
    manager = KRSManager(db)

    # Act & Assert
    with pytest.raises(KRSValidationError) as exc_info:
        manager.add_course(mahasiswa_budi.nim, "20251", "MT201")

    pesan = str(exc_info.value)
    assert "Prasyarat tidak terpenuhi" in pesan
    assert "Kalkulus 1" in pesan


def test_dua_mk_senin_pagi_bertumpuk_ditolak_dengan_kedua_nama_mk(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """Dua MK pada hari Senin pagi dengan jam bertumpuk ditolak dan menyebut kedua nama MK."""
    # Arrange: Budi sudah mengambil Algoritma (Senin 08:00-10:30)
    manager = KRSManager(db)
    manager.add_course(mahasiswa_budi.nim, "20251", "IF101")

    # Act & Assert: tambah Pemrograman Dasar (Senin 09:00-11:30) harus ditolak sebagai bentrok
    with pytest.raises(KRSValidationError) as exc_info:
        manager.add_course(mahasiswa_budi.nim, "20251", "IF102")

    pesan = str(exc_info.value)
    assert "Algoritma" in pesan
    assert "Pemrograman Dasar" in pesan


# ==============================================================================
# 2. Integration Test KRSManager + Database Test
# ==============================================================================


def test_submit_krs_kosong_ditolak_validation_error(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
) -> None:
    """submit_krs pada KRS kosong harus ditolak dengan KRSValidationError."""
    # Arrange
    krs = _buat_krs_draft(db, mahasiswa_budi.nim)
    manager = KRSManager(db)

    # Act & Assert
    with pytest.raises(KRSValidationError, match="belum memiliki mata kuliah"):
        manager.submit_krs(mahasiswa_budi.nim, krs.semester, requester_nim=mahasiswa_budi.nim)

    db.expire_all()
    krs_db = db.get(KRS, krs.id)
    assert krs_db is not None
    assert krs_db.status == KRSStatus.DRAFT
    assert krs_db.submitted_at is None


def test_submit_krs_valid_ubah_status_catat_timestamp_dan_log(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """submit_krs pada KRS valid mengubah status ke submitted, mengisi submitted_at, dan mencatat KRSLog."""
    # Arrange
    krs = _buat_krs_draft(db, mahasiswa_budi.nim)
    manager = KRSManager(db)
    manager.add_course(mahasiswa_budi.nim, krs.semester, "IF101")

    # Act
    hasil = manager.submit_krs(mahasiswa_budi.nim, krs.semester, requester_nim=mahasiswa_budi.nim)

    # Assert
    assert hasil.status == KRSStatus.SUBMITTED
    assert hasil.submitted_at is not None

    logs = list(
        db.scalars(
            select(KRSLog).where(KRSLog.krs_id == krs.id, KRSLog.aksi == "submit")
        ).all()
    )
    assert len(logs) == 1
    assert logs[0].oleh == mahasiswa_budi.nim


def test_submit_krs_dua_kali_raise_transition_error_tanpa_validasi_ulang(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """submit_krs kedua kali melempar TransitionError (409) secara fail-fast tanpa memanggil validate_krs."""
    # Arrange
    krs = _buat_krs_draft(db, mahasiswa_budi.nim)
    manager = KRSManager(db)
    manager.add_course(mahasiswa_budi.nim, krs.semester, "IF101")
    manager.submit_krs(mahasiswa_budi.nim, krs.semester, requester_nim=mahasiswa_budi.nim)

    # Act & Assert
    with patch.object(manager, "validate_krs") as spy_validate:
        with pytest.raises(TransitionError) as exc_info:
            manager.submit_krs(mahasiswa_budi.nim, krs.semester, requester_nim=mahasiswa_budi.nim)

    assert exc_info.value.status_code == 409
    spy_validate.assert_not_called()


def test_approve_krs_sah_simpan_status_timestamp_log_dan_notifikasi(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """approve_krs oleh dosen PA sah menyimpan status approved, approved_at, KRSLog, dan Notifikasi."""
    # Arrange
    krs = _buat_krs_draft(db, mahasiswa_budi.nim, dosen_pa="DOSEN001")
    manager = KRSManager(db)
    manager.add_course(mahasiswa_budi.nim, krs.semester, "IF101")
    submitted = manager.submit_krs(mahasiswa_budi.nim, krs.semester, requester_nim=mahasiswa_budi.nim)

    # Act
    approved = manager.approve_krs(
        nim=mahasiswa_budi.nim,
        semester=krs.semester,
        dosen_pa_id="DOSEN001",
        version=submitted.version,
    )

    # Assert
    assert approved.status == KRSStatus.APPROVED
    assert approved.approved_at is not None

    approve_logs = list(
        db.scalars(
            select(KRSLog).where(KRSLog.krs_id == krs.id, KRSLog.aksi == "approve")
        ).all()
    )
    assert len(approve_logs) == 1
    assert approve_logs[0].oleh == "DOSEN001"

    notifs = list(
        db.scalars(select(Notifikasi).where(Notifikasi.nim == mahasiswa_budi.nim)).all()
    )
    assert len(notifs) == 1
    assert notifs[0].dibaca is False
    assert "disetujui" in notifs[0].pesan.lower()


@pytest.mark.parametrize("target_model_gagal", [KRSLog, Notifikasi])
def test_approve_krs_rollback_atomik_saat_simpan_log_atau_notifikasi_gagal(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
    monkeypatch: pytest.MonkeyPatch,
    target_model_gagal: type,
) -> None:
    """Kegagalan saat menyimpan KRSLog atau Notifikasi memicu rollback penuh tanpa perubahan parsial."""
    # Arrange
    krs = _buat_krs_draft(db, mahasiswa_budi.nim, dosen_pa="DOSEN001")
    manager = KRSManager(db)
    manager.add_course(mahasiswa_budi.nim, krs.semester, "IF101")
    submitted = manager.submit_krs(mahasiswa_budi.nim, krs.semester, requester_nim=mahasiswa_budi.nim)
    version_sebelum = submitted.version

    original_add = db.add

    def failing_add(instance, _warn=True):
        if isinstance(instance, target_model_gagal):
            raise RuntimeError(f"Simulasi gagal simpan {target_model_gagal.__name__}")
        return original_add(instance, _warn=_warn)

    monkeypatch.setattr(db, "add", failing_add)

    # Act & Assert
    with pytest.raises(RuntimeError, match="Simulasi gagal simpan"):
        manager.approve_krs(
            nim=mahasiswa_budi.nim,
            semester=krs.semester,
            dosen_pa_id="DOSEN001",
            version=version_sebelum,
        )

    # Verifikasi rollback atomik penuh di database
    db.expire_all()
    krs_db = db.get(KRS, krs.id)
    assert krs_db is not None
    assert krs_db.status == KRSStatus.SUBMITTED
    assert krs_db.approved_at is None
    assert krs_db.version == version_sebelum
    assert (
        db.scalar(
            select(func.count(KRSLog.id)).where(
                KRSLog.krs_id == krs.id,
                KRSLog.aksi == "approve",
            )
        )
        == 0
    )
    assert (
        db.scalar(
            select(func.count(Notifikasi.id)).where(
                Notifikasi.nim == mahasiswa_budi.nim
            )
        )
        == 0
    )


def test_approve_krs_layar_basi_optimistic_lock_raise_krs_lock_error(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """Mengubah KRS menaikkan version lewat diubah_pada; approve dengan version lama ditolak KRSLockError (409)."""
    # Arrange: buat KRS draft, tambah MK pertama, lalu catat version awal
    krs = _buat_krs_draft(db, mahasiswa_budi.nim, dosen_pa="DOSEN001")
    manager = KRSManager(db)
    manager.add_course(mahasiswa_budi.nim, krs.semester, "IF101")
    db.refresh(krs)
    version_lama = krs.version

    # Ubah KRS (tambah MK kedua -> menyentuh diubah_pada sehingga version naik), lalu submit
    manager.add_course(mahasiswa_budi.nim, krs.semester, "MT101")
    db.refresh(krs)
    assert krs.version > version_lama

    submitted = manager.submit_krs(mahasiswa_budi.nim, krs.semester, requester_nim=mahasiswa_budi.nim)
    assert submitted.version > version_lama

    # Act & Assert: dosen mencoba approve memakai version_lama -> KRSLockError (409)
    with pytest.raises(KRSLockError, match="muat ulang") as exc_info:
        manager.approve_krs(
            nim=mahasiswa_budi.nim,
            semester=krs.semester,
            dosen_pa_id="DOSEN001",
            version=version_lama,
        )

    assert exc_info.value.status_code == 409
    db.expire_all()
    assert db.get(KRS, krs.id).status == KRSStatus.SUBMITTED


def test_revise_krs_tanpa_catatan_ditolak_dan_dengan_catatan_bisa_edit_lalu_submit_ulang(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """revise_krs menolak catatan kosong; bila valid, status menjadi revision lalu bisa edit dan submit ulang."""
    # Arrange
    krs = _buat_krs_draft(db, mahasiswa_budi.nim, dosen_pa="DOSEN001")
    manager = KRSManager(db)
    manager.add_course(mahasiswa_budi.nim, krs.semester, "IF101")
    submitted = manager.submit_krs(mahasiswa_budi.nim, krs.semester, requester_nim=mahasiswa_budi.nim)

    # Act & Assert 1: catatan kosong / whitespace ditolak KRSValidationError
    with pytest.raises(KRSValidationError, match="Catatan revisi"):
        manager.revise_krs(
            nim=mahasiswa_budi.nim,
            semester=krs.semester,
            dosen_pa_id="DOSEN001",
            catatan="   ",
            version=submitted.version,
        )

    # Act 2: revise dengan catatan valid -> status revision + log + notifikasi
    revised = manager.revise_krs(
        nim=mahasiswa_budi.nim,
        semester=krs.semester,
        dosen_pa_id="DOSEN001",
        catatan="Tambahkan mata kuliah wajib Kalkulus 1",
        version=submitted.version,
    )

    # Assert 2
    assert revised.status == KRSStatus.REVISION
    assert revised.catatan_revisi == "Tambahkan mata kuliah wajib Kalkulus 1"
    assert (
        db.scalar(
            select(func.count(KRSLog.id)).where(
                KRSLog.krs_id == krs.id,
                KRSLog.aksi == "revise",
            )
        )
        == 1
    )
    assert (
        db.scalar(
            select(func.count(Notifikasi.id)).where(
                Notifikasi.nim == mahasiswa_budi.nim
            )
        )
        == 1
    )

    # Act 3: mahasiswa menambah MK (Kalkulus 1) saat status revision lalu submit ulang
    manager.add_course(mahasiswa_budi.nim, krs.semester, "MT101")
    resubmitted = manager.submit_krs(
        mahasiswa_budi.nim,
        krs.semester,
        requester_nim=mahasiswa_budi.nim,
    )

    # Assert 3
    assert resubmitted.status == KRSStatus.SUBMITTED
    assert {d.kode_mk for d in resubmitted.details} == {"IF101", "MT101"}


# ==============================================================================
# 3. API Test (FastAPI TestClient)
# ==============================================================================


def test_api_approve_oleh_dosen_lain_return_403(
    client,
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """POST /api/krs/{nim}/{semester}/approve oleh dosen selain dosen PA mengembalikan HTTP 403."""
    # Arrange
    krs = _buat_krs_draft(db, mahasiswa_budi.nim, dosen_pa="DOSEN001")
    manager = KRSManager(db)
    manager.add_course(mahasiswa_budi.nim, krs.semester, "IF101")
    submitted = manager.submit_krs(mahasiswa_budi.nim, krs.semester)

    # Act
    res = client.post(
        f"/api/krs/{mahasiswa_budi.nim}/{krs.semester}/approve",
        json={"dosen_pa_id": "DOSEN999", "version": submitted.version},
    )

    # Assert
    assert res.status_code == 403
    assert "bukan dosen pa" in res.json()["detail"].lower()
    db.expire_all()
    assert db.get(KRS, krs.id).status == KRSStatus.SUBMITTED


def test_api_approve_langsung_dari_draft_return_409(
    client,
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """POST /api/krs/{nim}/{semester}/approve langsung dari status draft mengembalikan HTTP 409."""
    # Arrange
    krs = _buat_krs_draft(db, mahasiswa_budi.nim, dosen_pa="DOSEN001")

    # Act
    res = client.post(
        f"/api/krs/{mahasiswa_budi.nim}/{krs.semester}/approve",
        json={"dosen_pa_id": "DOSEN001", "version": krs.version},
    )

    # Assert
    assert res.status_code == 409
    assert "draft -> approved" in res.json()["detail"]


def test_api_approve_dengan_version_lama_return_409(
    client,
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """POST /api/krs/{nim}/{semester}/approve dengan version lama mengembalikan HTTP 409."""
    # Arrange
    krs = _buat_krs_draft(db, mahasiswa_budi.nim, dosen_pa="DOSEN001")
    version_lama = krs.version
    manager = KRSManager(db)
    manager.add_course(mahasiswa_budi.nim, krs.semester, "IF101")
    submitted = manager.submit_krs(mahasiswa_budi.nim, krs.semester)
    assert submitted.version > version_lama

    # Act
    res = client.post(
        f"/api/krs/{mahasiswa_budi.nim}/{krs.semester}/approve",
        json={"dosen_pa_id": "DOSEN001", "version": version_lama},
    )

    # Assert
    assert res.status_code == 409
    assert "muat ulang" in res.json()["detail"].lower()


@pytest.mark.parametrize("status_terkunci", [KRSStatus.SUBMITTED, KRSStatus.APPROVED])
def test_api_add_dan_remove_course_saat_submitted_atau_approved_return_409(
    client,
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
    status_terkunci: KRSStatus,
) -> None:
    """POST /api/krs/courses dan DELETE .../courses/{kode_mk} saat submitted/approved mengembalikan HTTP 409."""
    # Arrange
    krs = _buat_krs_draft(db, mahasiswa_budi.nim, dosen_pa="DOSEN001")
    manager = KRSManager(db)
    manager.add_course(mahasiswa_budi.nim, krs.semester, "IF101")
    submitted = manager.submit_krs(mahasiswa_budi.nim, krs.semester)

    if status_terkunci == KRSStatus.APPROVED:
        manager.approve_krs(
            nim=mahasiswa_budi.nim,
            semester=krs.semester,
            dosen_pa_id="DOSEN001",
            version=submitted.version,
        )

    # Act
    res_add = client.post(
        "/api/krs/courses",
        json={
            "nim": mahasiswa_budi.nim,
            "semester": krs.semester,
            "kode_mk": "MT101",
        },
    )
    res_del = client.delete(
        f"/api/krs/{mahasiswa_budi.nim}/{krs.semester}/courses/IF101"
    )

    # Assert
    assert res_add.status_code == 409
    assert res_del.status_code == 409


# ==============================================================================
# 4. Pengujian Regresi Audit (Guard Model, Real StaleDataError, Rollback Pasca-Flush)
# ==============================================================================


def test_model_krs_melarang_mutasi_status_langsung_di_luar_transition(
    db: Session,
    mahasiswa_budi: CalonMahasiswa,
) -> None:
    """Mutasi langsung `krs.status = ...` di luar `transition()` ditolak oleh guard model."""
    # Arrange
    krs = _buat_krs_draft(db, mahasiswa_budi.nim, dosen_pa="DOSEN001")

    # Act & Assert
    with pytest.raises(TransitionError, match="transition"):
        krs.status = KRSStatus.APPROVED

    assert krs.status == KRSStatus.DRAFT


def test_stale_data_error_asli_dua_sesi_diterjemahkan_ke_krs_lock_error(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """Konflik versi optimis nyata (`StaleDataError` dari `version_id_col`) diterjemahkan ke KRSLockError (409)."""
    # Arrange: buat KRS draft, lalu buka sesi kedua terhadap engine yang sama
    from sqlalchemy.orm import sessionmaker

    krs = _buat_krs_draft(db, mahasiswa_budi.nim, dosen_pa="DOSEN001")
    SessionFactory = sessionmaker(autocommit=False, autoflush=False, bind=db.get_bind())
    sesi_lain = SessionFactory()

    try:
        manager = KRSManager(db)
        orig_krs_terkunci = manager._krs_terkunci

        def kunci_lalu_ubah_di_sesi_lain(nim: str, semester: str, *, create_if_missing: bool = True):
            # Sesi utama membaca krs (version=1), lalu sesi lain lebih dulu commit menaikkan version -> 2
            krs_utama = orig_krs_terkunci(nim, semester, create_if_missing=create_if_missing)
            krs_sesi_lain = sesi_lain.get(KRS, krs_utama.id)
            assert krs_sesi_lain is not None
            krs_sesi_lain.dosen_pa = "DOSEN002"
            sesi_lain.commit()
            return krs_utama

        # Act & Assert: saat sesi utama commit add_course, SQLAlchemy memicu StaleDataError asli -> KRSLockError (409)
        with patch.object(manager, "_krs_terkunci", side_effect=kunci_lalu_ubah_di_sesi_lain):
            with pytest.raises(KRSLockError, match="KRS berubah oleh transaksi lain") as exc_info:
                manager.add_course(mahasiswa_budi.nim, krs.semester, "IF101")

        assert exc_info.value.status_code == 409
        db.expire_all()
        assert (
            db.scalar(
                select(func.count(KRSLog.id)).where(KRSLog.krs_id == krs.id)
            )
            == 0
        )
    finally:
        sesi_lain.close()


def test_approve_krs_rollback_atomik_saat_flush_setelah_update_krs_gagal(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """Kegagalan SQL pada saat flush/commit SETELAH UPDATE krs tetap membatalkan seluruh transaksi secara atomik."""
    # Arrange
    from sqlalchemy import event

    krs = _buat_krs_draft(db, mahasiswa_budi.nim, dosen_pa="DOSEN001")
    manager = KRSManager(db)
    manager.add_course(mahasiswa_budi.nim, krs.semester, "IF101")
    submitted = manager.submit_krs(mahasiswa_budi.nim, krs.semester, requester_nim=mahasiswa_budi.nim)
    version_sebelum = submitted.version

    engine = db.get_bind()

    def gagal_saat_insert_krs_log(conn, cursor, statement, parameters, context, executemany):
        if "INSERT INTO krs_log" in statement:
            raise RuntimeError("Simulasi kegagalan DB tepat saat INSERT krs_log pasca UPDATE krs")

    event.listen(engine, "before_cursor_execute", gagal_saat_insert_krs_log)
    try:
        # Act & Assert
        with pytest.raises(RuntimeError, match="Simulasi kegagalan DB"):
            manager.approve_krs(
                nim=mahasiswa_budi.nim,
                semester=krs.semester,
                dosen_pa_id="DOSEN001",
                version=version_sebelum,
            )
    finally:
        event.remove(engine, "before_cursor_execute", gagal_saat_insert_krs_log)

    # Assert: rollback membatalkan UPDATE krs yang sudah sempat dieksekusi di SQL engine
    db.expire_all()
    krs_db = db.get(KRS, krs.id)
    assert krs_db is not None
    assert krs_db.status == KRSStatus.SUBMITTED
    assert krs_db.approved_at is None
    assert krs_db.version == version_sebelum
    assert (
        db.scalar(
            select(func.count(KRSLog.id)).where(
                KRSLog.krs_id == krs.id,
                KRSLog.aksi == "approve",
            )
        )
        == 0
    )
    assert (
        db.scalar(
            select(func.count(Notifikasi.id)).where(
                Notifikasi.nim == mahasiswa_budi.nim
            )
        )
        == 0
    )
