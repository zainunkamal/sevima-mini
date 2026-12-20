"""Pengujian API FastAPI untuk seluruh endpoint modul KRS (/api/krs)."""

from datetime import time

import pytest
from sqlalchemy.orm import Session

from app.models.krs import KRS, KRSDetail, KRSStatus, MataKuliah, SkalaNilai
from app.models.pmb import CalonMahasiswa, StatusPMB


@pytest.fixture
def krs_seed(db: Session, prodi_ti) -> dict:
    db.add_all(
        [
            SkalaNilai(huruf="A", bobot=4),
            SkalaNilai(huruf="B", bobot=3),
            SkalaNilai(huruf="C", bobot=2),
            SkalaNilai(huruf="D", bobot=1),
            SkalaNilai(huruf="E", bobot=0),
        ]
    )
    budi = CalonMahasiswa(
        nama_lengkap="Budi Santoso",
        email="budi.api.krs@example.com",
        phone="081234567890",
        program_studi_id=prodi_ti.id,
        status=StatusPMB.APPROVED,
        nim="20240010001",
    )
    mk1 = MataKuliah(kode_mk="IF101", nama="Algoritma", sks=3, hari=1, jam_mulai=time(8, 0), jam_selesai=time(10, 30))
    mk2 = MataKuliah(kode_mk="IF201", nama="Struktur Data", sks=3, hari=2, jam_mulai=time(8, 0), jam_selesai=time(10, 30))
    mk3 = MataKuliah(kode_mk="IF103", nama="Logika Informatika", sks=2, hari=1, jam_mulai=time(10, 30), jam_selesai=time(12, 10))
    db.add_all([budi, mk1, mk2, mk3])
    db.flush()
    mk2.prasyarat.append(mk1)
    db.commit()
    return {"nim": budi.nim}


def test_krs_api_lifecycle_dan_translasi_status_http(client, db: Session, krs_seed) -> None:
    """Menguji POST/GET/validate/DELETE /api/krs beserta translasi 400/404/409 dan validasi path semester."""
    nim = krs_seed["nim"]

    # 1. POST /api/krs/courses -> 201 Created
    res_add = client.post("/api/krs/courses", json={"nim": nim, "semester": "20251", "kode_mk": "IF101"})
    assert res_add.status_code == 201
    assert res_add.json()["kode_mk"] == "IF101"
    assert res_add.json()["mata_kuliah"]["sks"] == 3

    # 2. Tambah MK bersambung -> 201 Created
    res_add2 = client.post("/api/krs/courses", json={"nim": nim, "semester": "20251", "kode_mk": "IF103"})
    assert res_add2.status_code == 201

    # 3. GET /api/krs/{nim}/{semester} -> 200 dengan total_sks = 5
    res_get = client.get(f"/api/krs/{nim}/20251")
    assert res_get.status_code == 200
    body = res_get.json()
    assert body["total_sks"] == 5
    assert len(body["details"]) == 2

    # 4. GET /api/krs/{nim}/{semester}/validate -> 200 valid=True
    res_val = client.get(f"/api/krs/{nim}/20251/validate")
    assert res_val.status_code == 200
    assert res_val.json()["valid"] is True
    assert res_val.json()["total_errors"] == 0

    # 5. Validasi gagal (prasyarat belum lulus) -> 400
    res_400 = client.post("/api/krs/courses", json={"nim": nim, "semester": "20251", "kode_mk": "IF201"})
    assert res_400.status_code == 400
    assert "Algoritma" in res_400.json()["detail"]

    # 6. MK tidak ditemukan -> 404
    res_404 = client.post("/api/krs/courses", json={"nim": nim, "semester": "20251", "kode_mk": "XX999"})
    assert res_404.status_code == 404

    # 7. Path parameter semester invalid (bukan 5 digit YYYY[1|2]) -> 400
    res_bad_sem = client.get(f"/api/krs/{nim}/2025")
    assert res_bad_sem.status_code == 400
    assert any("semester" in err for err in res_bad_sem.json()["errors"])

    # 8. DELETE /api/krs/{nim}/{semester}/courses/{kode_mk} -> 204
    res_del = client.delete(f"/api/krs/{nim}/20251/courses/IF103")
    assert res_del.status_code == 204
    assert client.get(f"/api/krs/{nim}/20251").json()["total_sks"] == 3

    # 9. Status approved -> 409 Conflict
    krs = db.query(KRS).filter_by(nim=nim, semester="20251").first()
    krs.transition(KRSStatus.SUBMITTED, "mahasiswa")
    krs.transition(KRSStatus.APPROVED, "dosen_pa")
    db.commit()
    res_409 = client.post("/api/krs/courses", json={"nim": nim, "semester": "20251", "kode_mk": "IF103"})
    assert res_409.status_code == 409
