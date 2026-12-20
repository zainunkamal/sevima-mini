"""Suite pengujian pytest (pola AAA) untuk fitur rekomendasi KRS berbasis CSP backtracking.

Mencakup:
1. Isolasi domain (`krs_recommender.py` bebas FastAPI / `HTTPException`).
2. Prioritas mata kuliah wajib di atas pilihan meski pilihan punya SKS lebih besar.
3. Constraint prasyarat (`prasyarat_belum_lulus`), bentrok jadwal ketat `<` (bersambung diizinkan),
   dan batas maksimal 24 SKS beserta alasan spesifik MK yang tidak masuk.
4. Dukungan multi-kandidat kelas/jadwal untuk kode MK yang sama (CSP memilih kelas bebas bentrok).
5. Aturan wajib gatekeeper: hasil rekomendasi WAJIB lolos `KRSManager.validate_krs()`
   (bila validator menolak, preview maupun `terapkan=True` gagal dan rollback penuh).
6. Endpoint `POST /api/krs/{nim}/{semester}/recommend` via FastAPI `TestClient` (`200`, `400`, `404`, `409`).
"""

import ast
from datetime import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.krs import KRS, KRSDetail, KRSStatus, MataKuliah, SkalaNilai
from app.models.pmb import CalonMahasiswa, StatusPMB
from app.services.krs_exceptions import KRSLockError, KRSNotFoundError, KRSValidationError
from app.services.krs_manager import KRSManager
from app.services.krs_recommender import KRSRecommender
from app.services.krs_validators import (
    KRSContext,
    MAX_SKS,
    ValidationResult,
    Validator,
    create_default_krs_validators,
)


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
        nama_lengkap="Budi Recommender",
        email="budi.recommender@example.com",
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
def katalog_lengkap(db: Session) -> dict[str, MataKuliah]:
    items = [
        # Senin: IF101 (08:00-10:30, 3 SKS) bentrok dengan PIL1 (08:00-09:30, 3 SKS) & PIL2 (09:30-11:00, 3 SKS),
        # tetapi bersambung persis (TIDAK bentrok) dengan IF103 (10:30-12:10, 2 SKS).
        _buat_mk("IF101", "Algoritma", 3, 1, time(8, 0), time(10, 30)),
        _buat_mk("PIL1", "Desain Web", 3, 1, time(8, 0), time(9, 30)),
        _buat_mk("PIL2", "Animasi 3D", 3, 1, time(9, 30), time(11, 0)),
        _buat_mk("IF103", "Logika Informatika", 2, 1, time(10, 30), time(12, 10)),
        _buat_mk("MT101", "Kalkulus 1", 3, 1, time(13, 0), time(15, 30)),
        # Prasyarat: MT201 mensyaratkan MT101
        _buat_mk("MT201", "Kalkulus 2", 3, 2, time(8, 0), time(10, 30)),
        # Pool tambahan non-bentrok untuk uji batas 24 SKS (masing-masing 4 SKS)
        _buat_mk("MK4A", "Sistem Terdistribusi", 4, 2, time(13, 0), time(16, 0)),
        _buat_mk("MK4B", "Keamanan Informasi", 4, 3, time(8, 0), time(11, 0)),
        _buat_mk("MK4C", "Kecerdasan Buatan", 4, 3, time(13, 0), time(16, 0)),
        _buat_mk("MK4D", "Komputasi Awan", 4, 4, time(8, 0), time(11, 0)),
        _buat_mk("MK4E", "Pembelajaran Mesin", 4, 4, time(13, 0), time(16, 0)),
        _buat_mk("MK4F", "Rekayasa Data", 4, 5, time(8, 0), time(11, 0)),
        _buat_mk("MK4G", "Manajemen Proyek TI", 4, 5, time(13, 0), time(16, 0)),
    ]
    db.add_all(items)
    db.flush()

    by_code = {mk.kode_mk: mk for mk in items}
    by_code["MT201"].prasyarat.append(by_code["MT101"])
    db.commit()
    return by_code


# ==============================================================================
# 1. Batasan Arsitektur
# ==============================================================================


def test_krs_recommender_bebas_fastapi_dan_http_exception() -> None:
    """Modul app/services/krs_recommender.py harus murni domain tanpa FastAPI/HTTPException."""
    source = Path("app/services/krs_recommender.py").read_text(encoding="utf-8")
    tree = ast.parse(source)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert "fastapi" not in alias.name.lower()
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert "fastapi" not in node.module.lower()
            for alias in node.names:
                assert alias.name != "HTTPException"


# ==============================================================================
# 2. Unit & Integration Test Backtracking CSP
# ==============================================================================


def test_wajib_diprioritaskan_di_atas_pilihan_meski_sks_pilihan_lebih_besar(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_lengkap: dict[str, MataKuliah],
) -> None:
    """1 MK wajib (3 SKS) yang bentrok dengan 2 MK pilihan (total 6 SKS) tetap diprioritaskan."""
    # Arrange: IF101 (wajib, 3 SKS, 08:00-10:30) bentrok dengan PIL1 (08:00-09:30) & PIL2 (09:30-11:00)
    # sementara IF103 (pilihan, 10:30-12:10) bersambung persis (tidak bentrok).
    recommender = KRSRecommender(db)

    # Act
    hasil = recommender.recommend(
        nim=mahasiswa_budi.nim,
        semester="20251",
        wajib=["IF101"],
        pilihan=["PIL1", "PIL2", "IF103"],
    )

    # Assert: IF101 wajib masuk, IF103 bersambung ikut masuk, PIL1 & PIL2 ditolak dengan alasan bentrok
    kode_rekom = {m.kode_mk for m in hasil.rekomendasi}
    assert kode_rekom == {"IF101", "IF103"}
    assert hasil.total_sks == 5
    assert hasil.lolos_validasi is True

    ditolak_map = {d.kode_mk: d for d in hasil.ditolak}
    assert set(ditolak_map.keys()) == {"PIL1", "PIL2"}
    assert "bentrok" in ditolak_map["PIL1"].alasan.lower()
    assert "Algoritma" in ditolak_map["PIL1"].alasan
    assert "bentrok" in ditolak_map["PIL2"].alasan.lower()


def test_prasyarat_belum_lulus_ditolak_dan_lolos_setelah_lulus_semester_sebelumnya(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_lengkap: dict[str, MataKuliah],
) -> None:
    """MT201 (butuh Kalkulus 1) ditolak sebelum lulus, lalu diterima setelah lulus di semester lalu."""
    # Arrange
    recommender = KRSRecommender(db)

    # Act 1: belum lulus Kalkulus 1
    hasil_awal = recommender.recommend(
        nim=mahasiswa_budi.nim,
        semester="20251",
        wajib=["IF101", "MT201"],
        pilihan=["XX999"],
    )

    # Assert 1: MT201 ditolak karena prasyarat Kalkulus 1, XX999 tidak ditemukan
    assert [m.kode_mk for m in hasil_awal.rekomendasi] == ["IF101"]
    ditolak_1 = {d.kode_mk: d for d in hasil_awal.ditolak}
    assert "Prasyarat tidak terpenuhi" in ditolak_1["MT201"].alasan
    assert "Kalkulus 1" in ditolak_1["MT201"].alasan
    assert "tidak ditemukan" in ditolak_1["XX999"].alasan.lower()

    # Arrange 2: lulus MT101 dengan nilai 'B' pada KRS approved semester 20242
    krs_lalu = KRS(
        nim=mahasiswa_budi.nim,
        semester="20242",
        status=KRSStatus.APPROVED,
    )
    db.add(krs_lalu)
    db.flush()
    db.add(KRSDetail(krs_id=krs_lalu.id, kode_mk="MT101", nilai="B"))
    db.commit()

    # Act 2: rekomendasikan kembali di semester 20251
    hasil_lulus = recommender.recommend(
        nim=mahasiswa_budi.nim,
        semester="20251",
        wajib=["IF101", "MT201"],
        pilihan=[],
    )

    # Assert 2: MT201 kini masuk rekomendasi
    assert {m.kode_mk for m in hasil_lulus.rekomendasi} == {"IF101", "MT201"}
    assert hasil_lulus.ditolak == []


def test_batas_24_sks_memaksimalkan_wajib_dan_menjelaskan_alasan_kelebihan_sks(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_lengkap: dict[str, MataKuliah],
) -> None:
    """Total SKS tidak pernah melebihi MAX_SKS (24) dan MK yang melampaui kuota dicatat alasannya."""
    # Arrange: 7 MK masing-masing 4 SKS = 28 SKS (4 wajib = 16 SKS, 3 pilihan = 12 SKS)
    recommender = KRSRecommender(db)

    # Act
    hasil = recommender.recommend(
        nim=mahasiswa_budi.nim,
        semester="20251",
        wajib=["MK4A", "MK4B", "MK4C", "MK4D"],
        pilihan=["MK4E", "MK4F", "MK4G"],
    )

    # Assert: seluruh 4 MK wajib (16 SKS) + 2 MK pilihan (8 SKS) = tepat 24 SKS; 1 pilihan ditolak
    kode_rekom = {m.kode_mk for m in hasil.rekomendasi}
    assert {"MK4A", "MK4B", "MK4C", "MK4D"}.issubset(kode_rekom)
    assert len(kode_rekom) == 6
    assert hasil.total_sks == MAX_SKS
    assert len(hasil.ditolak) == 1
    assert "melebihi batas 24" in hasil.ditolak[0].alasan


def test_multi_kelas_kandidat_csp_memilih_kelas_yang_bebas_bentrok(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
) -> None:
    """Jika satu kode MK punya beberapa kandidat kelas/jadwal, CSP memilih kelas yang tidak bentrok."""
    # Arrange: MK_WAJIB (Senin 08:00-10:30); MK_PIL punya 2 kelas (Kelas A bentrok, Kelas B Selasa bebas)
    kandidat = [
        SimpleNamespace(
            kode_mk="IF101",
            nama="Algoritma",
            sks=3,
            hari=1,
            jam_mulai=time(8, 0),
            jam_selesai=time(10, 30),
        ),
        SimpleNamespace(
            kode_mk="IF301",
            nama="Grafika Komputer (Kelas A)",
            sks=3,
            hari=1,
            jam_mulai=time(9, 0),
            jam_selesai=time(11, 30),
        ),
        SimpleNamespace(
            kode_mk="IF301",
            nama="Grafika Komputer (Kelas B)",
            sks=3,
            hari=2,
            jam_mulai=time(9, 0),
            jam_selesai=time(11, 30),
        ),
    ]
    recommender = KRSRecommender(db)

    # Act
    hasil = recommender.recommend(
        nim=mahasiswa_budi.nim,
        semester="20251",
        wajib=["IF101"],
        pilihan=["IF301"],
        kandidat=kandidat,  # type: ignore[arg-type]
    )

    # Assert: CSP memilih Kelas B pada hari Selasa
    assert len(hasil.rekomendasi) == 2
    by_code = {m.kode_mk: m for m in hasil.rekomendasi}
    assert by_code["IF301"].hari == 2
    assert by_code["IF301"].nama == "Grafika Komputer (Kelas B)"
    assert hasil.ditolak == []


def test_krs_manager_validate_krs_menjadi_pengambil_keputusan_akhir(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_lengkap: dict[str, MataKuliah],
) -> None:
    """Jika KRSManager.validate_krs menolak rekomendasi, preview & terapkan=True gagal dan rollback."""
    # Arrange: validator kustom di KRSManager menolak MK IF103 (mis. kuota penuh)
    class KuotaPenuhValidator(Validator):
        def _check(self, ctx: KRSContext) -> ValidationResult:
            if ctx.new_course.kode_mk == "IF103":
                return ValidationResult(ok=False, message="Kuota kelas Logika Informatika sudah penuh")
            return ValidationResult(ok=True)

    manager = KRSManager(
        db,
        validators=[*create_default_krs_validators(), KuotaPenuhValidator()],
    )
    recommender = KRSRecommender(db, manager=manager)

    # Act & Assert 1 (preview): ditolak oleh validate_krs
    with pytest.raises(KRSValidationError, match="Kuota kelas Logika Informatika sudah penuh"):
        recommender.recommend(
            nim=mahasiswa_budi.nim,
            semester="20251",
            wajib=["IF101"],
            pilihan=["IF103"],
            terapkan=False,
        )

    # Act & Assert 2 (terapkan=True): ditolak & di-rollback penuh tanpa menyisakan KRS/detail di DB
    with pytest.raises(KRSValidationError, match="Kuota kelas Logika Informatika sudah penuh"):
        recommender.recommend(
            nim=mahasiswa_budi.nim,
            semester="20251",
            wajib=["IF101"],
            pilihan=["IF103"],
            terapkan=True,
        )

    db.expire_all()
    assert db.scalar(select(KRS).where(KRS.nim == mahasiswa_budi.nim)) is None


def test_terapkan_rekomendasi_menyimpan_krs_dan_menolak_jika_terkunci(
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_lengkap: dict[str, MataKuliah],
) -> None:
    """terapkan=True menyimpan hasil ke KRS, memanggil validate_krs, dan ditolak KRSLockError saat submitted."""
    # Arrange
    manager = KRSManager(db)
    recommender = KRSRecommender(db, manager=manager)

    # Act 1: terapkan rekomendasi pada KRS baru -> tersimpan & validate_krs dipanggil
    with patch.object(manager, "validate_krs", wraps=manager.validate_krs) as spy_val:
        hasil = recommender.recommend(
            nim=mahasiswa_budi.nim,
            semester="20251",
            wajib=["IF101", "MT101"],
            pilihan=["IF103", "PIL1"],
            terapkan=True,
        )

    # Assert 1
    assert spy_val.call_count == 1
    assert hasil.terapkan is True
    assert {m.kode_mk for m in hasil.rekomendasi} == {"IF101", "MT101", "IF103"}
    krs = manager.get_krs(mahasiswa_budi.nim, "20251")
    assert {d.kode_mk for d in krs.details} == {"IF101", "MT101", "IF103"}
    assert krs.version >= 2

    # Act & Assert 2: submit KRS lalu coba terapkan=True -> ditolak KRSLockError (409)
    manager.submit_krs(mahasiswa_budi.nim, "20251", requester_nim=mahasiswa_budi.nim)
    with pytest.raises(KRSLockError):
        recommender.recommend(
            nim=mahasiswa_budi.nim,
            semester="20251",
            wajib=["IF101"],
            pilihan=[],
            terapkan=True,
        )


def test_recommend_nim_tidak_ditemukan_raise_not_found(db: Session) -> None:
    """NIM yang tidak terdaftar ditolak KRSNotFoundError (404)."""
    recommender = KRSRecommender(db)
    with pytest.raises(KRSNotFoundError):
        recommender.recommend(
            nim="99999999999",
            semester="20251",
            wajib=["IF101"],
            pilihan=[],
        )


# ==============================================================================
# 3. API Test (POST /api/krs/{nim}/{semester}/recommend)
# ==============================================================================


def test_api_recommend_krs_preview_terapkan_dan_error_codes(
    client,
    db: Session,
    skala_nilai,
    mahasiswa_budi: CalonMahasiswa,
    katalog_lengkap: dict[str, MataKuliah],
) -> None:
    """Menguji POST /api/krs/{nim}/{semester}/recommend untuk 200 (preview & terapkan), 400, 404, 409."""
    nim = mahasiswa_budi.nim

    # 1. Preview rekomendasi -> 200 OK (tidak membuat KRS di DB)
    res_preview = client.post(
        f"/api/krs/{nim}/20251/recommend",
        json={"wajib": ["IF101", "MT101"], "pilihan": ["PIL1", "IF103", "MT201"], "terapkan": False},
    )
    assert res_preview.status_code == 200
    body = res_preview.json()
    assert body["lolos_validasi"] is True
    assert body["terapkan"] is False
    assert body["total_sks"] == 8  # IF101 (3) + MT101 (3) + IF103 (2)
    assert {m["kode_mk"] for m in body["rekomendasi"]} == {"IF101", "MT101", "IF103"}
    assert {d["kode_mk"] for d in body["ditolak"]} == {"PIL1", "MT201"}
    assert db.scalar(select(KRS).where(KRS.nim == nim, KRS.semester == "20251")) is None

    # 2. Terapkan rekomendasi -> 200 OK & tersimpan ke KRS
    res_apply = client.post(
        f"/api/krs/{nim}/20251/recommend",
        json={"wajib": ["IF101", "MT101"], "pilihan": ["IF103"], "terapkan": True},
    )
    assert res_apply.status_code == 200
    assert res_apply.json()["terapkan"] is True
    assert client.get(f"/api/krs/{nim}/20251").json()["total_sks"] == 8

    # 3. Payload kosong (wajib & pilihan kosong) -> 400 Bad Request
    res_400 = client.post(
        f"/api/krs/{nim}/20251/recommend",
        json={"wajib": [], "pilihan": []},
    )
    assert res_400.status_code == 400

    # 4. NIM tidak ditemukan -> 404 Not Found
    res_404 = client.post(
        "/api/krs/20269999999/20251/recommend",
        json={"wajib": ["IF101"], "pilihan": []},
    )
    assert res_404.status_code == 404

    # 5. Terapkan saat status submitted -> 409 Conflict
    assert client.post(f"/api/krs/{nim}/20251/submit", json={"requester_nim": nim}).status_code == 200
    res_409 = client.post(
        f"/api/krs/{nim}/20251/recommend",
        json={"wajib": ["IF101"], "pilihan": [], "terapkan": True},
    )
    assert res_409.status_code == 409
