"""Suite pengujian pytest (pola AAA) untuk validator Chain of Responsibility KRS."""

from dataclasses import FrozenInstanceError
from datetime import time

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.krs import KRS, KRSDetail, KRSStatus, MataKuliah, SkalaNilai
from app.models.pmb import CalonMahasiswa, StatusPMB
from app.services.krs_validators import (
    MAX_SKS,
    ConflictValidator,
    DuplicateValidator,
    KRSContext,
    PrerequisiteValidator,
    SKSValidator,
    ValidationResult,
    build_chain,
    create_default_krs_validators,
)


def buat_mk(
    kode_mk: str,
    nama: str,
    sks: int = 3,
    hari: int = 1,
    jam_mulai: time = time(8, 0),
    jam_selesai: time = time(10, 30),
) -> MataKuliah:
    """Helper untuk membuat objek MataKuliah dummy untuk pengujian."""
    return MataKuliah(
        kode_mk=kode_mk,
        nama=nama,
        sks=sks,
        hari=hari,
        jam_mulai=jam_mulai,
        jam_selesai=jam_selesai,
    )


@pytest.fixture
def skala_nilai_default(db: Session) -> list[SkalaNilai]:
    """Mengisi skala nilai standar A=4, B=3, C=2, D=1, E=0."""
    skala = [
        SkalaNilai(huruf="A", bobot=4),
        SkalaNilai(huruf="B", bobot=3),
        SkalaNilai(huruf="C", bobot=2),
        SkalaNilai(huruf="D", bobot=1),
        SkalaNilai(huruf="E", bobot=0),
    ]
    db.add_all(skala)
    db.commit()
    return skala


@pytest.fixture
def mahasiswa_budi(db: Session, prodi_ti) -> CalonMahasiswa:
    """Fixture mahasiswa dummy Budi yang sudah approved dan memiliki NIM."""
    budi = CalonMahasiswa(
        nama_lengkap="Budi Santoso",
        email="budi.santoso@example.com",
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
    """Fixture katalog mata kuliah contoh beserta relasi prasyaratnya."""
    algoritma = buat_mk("IF101", "Algoritma", 3, 1, time(8, 0), time(10, 30))
    struktur_data = buat_mk("IF201", "Struktur Data", 3, 2, time(8, 0), time(10, 30))
    kalkulus_1 = buat_mk("MT101", "Kalkulus 1", 3, 1, time(13, 0), time(15, 30))
    kalkulus_2 = buat_mk("MT201", "Kalkulus 2", 3, 3, time(13, 0), time(15, 30))
    basis_data = buat_mk("IF202", "Basis Data", 3, 4, time(10, 0), time(12, 30))
    statistika = buat_mk("MT202", "Statistika", 2, 5, time(8, 0), time(9, 40))

    db.add_all([algoritma, struktur_data, kalkulus_1, kalkulus_2, basis_data, statistika])
    db.flush()

    # Arah prasyarat: Struktur Data butuh Algoritma; Kalkulus 2 butuh Kalkulus 1
    struktur_data.prasyarat.append(algoritma)
    kalkulus_2.prasyarat.append(kalkulus_1)
    db.commit()

    return {
        "IF101": algoritma,
        "IF201": struktur_data,
        "MT101": kalkulus_1,
        "MT201": kalkulus_2,
        "IF202": basis_data,
        "MT202": statistika,
    }


# ==============================================================================
# 1. Tes Parametrik ConflictValidator (Seluruh Kasus Batas Jadwal)
# ==============================================================================


@pytest.mark.parametrize(
    (
        "skenario",
        "hari_existing",
        "mulai_existing",
        "selesai_existing",
        "hari_baru",
        "mulai_baru",
        "selesai_baru",
        "expected_ok",
        "nama_hari_konflik",
    ),
    [
        (
            "bertumpuk_sebagian",
            1,
            time(8, 0),
            time(10, 30),
            1,
            time(9, 0),
            time(11, 0),
            False,
            "Senin",
        ),
        (
            "jadwal_di_dalam_jadwal_lain",
            1,
            time(8, 0),
            time(12, 0),
            1,
            time(9, 0),
            time(10, 0),
            False,
            "Senin",
        ),
        (
            "jam_persis_sama",
            1,
            time(9, 0),
            time(11, 0),
            1,
            time(9, 0),
            time(11, 0),
            False,
            "Senin",
        ),
        (
            "jadwal_bersambung_tidak_bentrok",
            1,
            time(9, 0),
            time(11, 30),
            1,
            time(11, 30),
            time(13, 0),
            True,
            "",
        ),
        (
            "hari_berbeda_jam_sama_tidak_bentrok",
            1,
            time(9, 0),
            time(11, 0),
            2,
            time(9, 0),
            time(11, 0),
            True,
            "",
        ),
    ],
    ids=[
        "bertumpuk_sebagian",
        "jadwal_di_dalam_jadwal_lain",
        "jam_persis_sama",
        "jadwal_bersambung_tidak_bentrok",
        "hari_berbeda_jam_sama_tidak_bentrok",
    ],
)
def test_conflict_validator_kasus_batas_dua_jadwal(
    db: Session,
    skenario: str,
    hari_existing: int,
    mulai_existing: time,
    selesai_existing: time,
    hari_baru: int,
    mulai_baru: time,
    selesai_baru: time,
    expected_ok: bool,
    nama_hari_konflik: str,
) -> None:
    """Menguji seluruh kasus batas irisan interval pada ConflictValidator."""
    # Arrange: siapkan satu MK existing dan satu MK baru sesuai skenario batas
    mk_existing = buat_mk("IF101", "Algoritma", 3, hari_existing, mulai_existing, selesai_existing)
    mk_baru = buat_mk("IF202", "Basis Data", 3, hari_baru, mulai_baru, selesai_baru)
    ctx = KRSContext(
        nim="20240010001",
        semester="20251",
        existing=[mk_existing],
        new_course=mk_baru,
        db=db,
    )
    validator = ConflictValidator()

    # Act: jalankan pemeriksaan konflik jadwal
    result = validator.validate(ctx)

    # Assert: verifikasi status ok serta nama kedua MK dan hari jika bentrok
    assert result.ok is expected_ok, f"Skenario '{skenario}' gagal: {result}"
    if not expected_ok:
        assert "Algoritma" in result.message
        assert "Basis Data" in result.message
        assert nama_hari_konflik in result.message


@pytest.mark.parametrize(
    ("nama_baru", "mulai_baru", "selesai_baru", "expected_ok", "mk_bertabrakan"),
    [
        # Tidak bentrok: slot sore setelah jadwal ke-4 (15:00-17:00)
        ("Statistika", time(15, 0), time(17, 0), True, None),
        # Bentrok di jadwal ke-4 (Basis Data 13:00-15:00)
        ("Jaringan Komputer", time(14, 0), time(16, 0), False, "Basis Data"),
    ],
    ids=["hari_penuh_tidak_bentrok", "hari_penuh_bentrok_di_jadwal_ke_n"],
)
def test_conflict_validator_satu_hari_penuh_banyak_jadwal(
    db: Session,
    nama_baru: str,
    mulai_baru: time,
    selesai_baru: time,
    expected_ok: bool,
    mk_bertabrakan: str | None,
) -> None:
    """Menguji hari penuh dengan banyak jadwal (tidak bentrok vs bentrok di jadwal ke-N)."""
    # Arrange: 4 mata kuliah bersambung penuh pada hari Senin (hari=1)
    jadwal_senin = [
        buat_mk("IF101", "Algoritma", 2, 1, time(7, 0), time(9, 0)),
        buat_mk("MT101", "Kalkulus 1", 2, 1, time(9, 0), time(11, 0)),
        buat_mk("IF201", "Struktur Data", 2, 1, time(11, 0), time(13, 0)),
        buat_mk("IF202", "Basis Data", 2, 1, time(13, 0), time(15, 0)),
    ]
    mk_baru = buat_mk("IF305", nama_baru, 2, 1, mulai_baru, selesai_baru)
    ctx = KRSContext(
        nim="20240010001",
        semester="20251",
        existing=jadwal_senin,
        new_course=mk_baru,
        db=db,
    )
    validator = ConflictValidator()

    # Act
    result = validator.validate(ctx)

    # Assert
    assert result.ok is expected_ok
    if not expected_ok and mk_bertabrakan is not None:
        assert nama_baru in result.message
        assert mk_bertabrakan in result.message
        assert "Senin" in result.message


# ==============================================================================
# 2. Tes SKSValidator (Batas Tepat 24 vs 25 SKS)
# ==============================================================================


def test_sks_validator_tepat_24_sks_lolos(db: Session) -> None:
    """Total tepat 24 SKS (21 + 3) harus tetap diizinkan."""
    # Arrange: 7 mata kuliah x 3 SKS = 21 SKS + MK baru 3 SKS = tepat 24 SKS
    existing = [buat_mk(f"MK{i:02d}", f"Mata Kuliah {i}", sks=3, hari=(i % 6) + 1) for i in range(7)]
    mk_baru = buat_mk("IF202", "Basis Data", sks=3, hari=4)
    ctx = KRSContext(nim="20240010001", semester="20251", existing=existing, new_course=mk_baru, db=db)
    validator = SKSValidator()

    # Act
    result = validator.validate(ctx)

    # Assert
    assert result.ok is True
    assert result.message == ""


def test_sks_validator_25_sks_gagal_dengan_angka_25_dan_24(db: Session) -> None:
    """Total 25 SKS (22 + 3) wajib ditolak dengan pesan menyebut 25 dan 24."""
    # Arrange: 6 x 3 SKS + 1 x 4 SKS = 22 SKS, ditambah MK baru 3 SKS = 25 SKS
    existing = [
        *[buat_mk(f"MK{i:02d}", f"Mata Kuliah {i}", sks=3, hari=(i % 6) + 1) for i in range(6)],
        buat_mk("MK06", "Proyek Perangkat Lunak", sks=4, hari=6),
    ]
    mk_baru = buat_mk("IF202", "Basis Data", sks=3, hari=4)
    ctx = KRSContext(nim="20240010001", semester="20251", existing=existing, new_course=mk_baru, db=db)
    validator = SKSValidator()

    # Act
    result = validator.validate(ctx)

    # Assert
    assert result.ok is False
    assert "25" in result.message
    assert str(MAX_SKS) in result.message


# ==============================================================================
# 3. Tes DuplicateValidator (Fail-Fast Sebelum SKS Meski SKS Hampir Penuh)
# ==============================================================================


def test_duplicate_validator_gagal_dengan_pesan_duplikat_bukan_sks(db: Session) -> None:
    """MK sama ditolak dengan pesan 'sudah ada di KRS', bukan pesan SKS meski SKS 22+3=25."""
    # Arrange: KRS Budi sudah berisi 22 SKS termasuk Algoritma (IF101, 3 SKS).
    # Menambah Algoritma lagi akan membuat total SKS 25 (> 24), namun rantai default
    # wajib berhenti di DuplicateValidator terlebih dahulu (fail-fast).
    mk_algoritma = buat_mk("IF101", "Algoritma", sks=3, hari=1, jam_mulai=time(8, 0), jam_selesai=time(10, 30))
    existing = [
        mk_algoritma,
        *[buat_mk(f"MK{i:02d}", f"Mata Kuliah {i}", sks=3, hari=(i % 6) + 1) for i in range(5)],
        buat_mk("MK05", "Proyek Akhir", sks=4, hari=6),
    ]  # Total existing = 3 + 15 + 4 = 22 SKS
    chain = build_chain(create_default_krs_validators())
    ctx = KRSContext(
        nim="20240010001",
        semester="20251",
        existing=existing,
        new_course=mk_algoritma,
        db=db,
    )

    # Act
    result = chain.validate(ctx)

    # Assert
    assert result.ok is False
    assert "sudah ada di KRS" in result.message
    assert "Algoritma" in result.message
    assert "SKS" not in result.message


# ==============================================================================
# 4. Tes PrerequisiteValidator & Verifikasi Arah Relationship Prasyarat
# ==============================================================================


@pytest.mark.parametrize("nilai_lulus", ["A", "B", "C"])
def test_prerequisite_validator_lulus_nilai_a_b_c_semester_sebelumnya(
    db: Session,
    skala_nilai_default,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
    nilai_lulus: str,
) -> None:
    """Prasyarat dengan nilai A, B, atau C pada semester sebelumnya harus lolos (cek via bobot)."""
    # Arrange: Budi lulus Algoritma (IF101) pada semester 20242 dengan nilai A/B/C
    krs_lalu = KRS(nim=mahasiswa_budi.nim, semester="20242", status=KRSStatus.APPROVED)
    krs_lalu.details.append(KRSDetail(kode_mk="IF101", nilai=nilai_lulus))
    db.add(krs_lalu)
    db.commit()

    ctx = KRSContext(
        nim=mahasiswa_budi.nim,
        semester="20251",
        existing=[],
        new_course=katalog_mk["IF201"],  # Struktur Data (butuh Algoritma)
        db=db,
    )
    validator = PrerequisiteValidator()

    # Act
    result = validator.validate(ctx)

    # Assert
    assert result.ok is True, f"Nilai '{nilai_lulus}' seharusnya dianggap lulus"
    assert result.message == ""


@pytest.mark.parametrize("nilai_tidak_lulus", ["D", "E", None])
def test_prerequisite_validator_gagal_nilai_d_e_atau_null(
    db: Session,
    skala_nilai_default,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
    nilai_tidak_lulus: str | None,
) -> None:
    """Prasyarat dengan nilai D, E, atau NULL tidak boleh dianggap lulus."""
    # Arrange: Budi mengambil Algoritma di semester 20242 dengan nilai D / E / NULL
    krs_lalu = KRS(nim=mahasiswa_budi.nim, semester="20242", status=KRSStatus.APPROVED)
    krs_lalu.details.append(KRSDetail(kode_mk="IF101", nilai=nilai_tidak_lulus))
    db.add(krs_lalu)
    db.commit()

    ctx = KRSContext(
        nim=mahasiswa_budi.nim,
        semester="20251",
        existing=[],
        new_course=katalog_mk["IF201"],  # Struktur Data (butuh Algoritma)
        db=db,
    )
    validator = PrerequisiteValidator()

    # Act
    result = validator.validate(ctx)

    # Assert
    assert result.ok is False
    assert "Prasyarat tidak terpenuhi" in result.message
    assert "Algoritma" in result.message


def test_prerequisite_validator_gagal_jika_diambil_di_semester_yang_sama(
    db: Session,
    skala_nilai_default,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """Prasyarat yang diambil di semester yang SAMA (meski bernilai A) harus ditolak."""
    # Arrange: Algoritma tercatat di semester aktif yang sama (20251)
    krs_aktif = KRS(nim=mahasiswa_budi.nim, semester="20251", status=KRSStatus.DRAFT)
    krs_aktif.details.append(KRSDetail(kode_mk="IF101", nilai="A"))
    db.add(krs_aktif)
    db.commit()

    ctx = KRSContext(
        nim=mahasiswa_budi.nim,
        semester="20251",
        existing=[],
        new_course=katalog_mk["IF201"],  # Struktur Data (butuh Algoritma)
        db=db,
    )
    validator = PrerequisiteValidator()

    # Act
    result = validator.validate(ctx)

    # Assert
    assert result.ok is False
    assert "Algoritma" in result.message


def test_arah_relationship_prasyarat_tidak_terbalik(
    db: Session,
    skala_nilai_default,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """Memastikan Struktur Data butuh Algoritma, BUKAN sebaliknya."""
    # Arrange: ambil kedua objek MK dari katalog
    algoritma = katalog_mk["IF101"]
    struktur_data = katalog_mk["IF201"]
    validator = PrerequisiteValidator()

    # Act: periksa arah relasi ORM dan hasil validasi untuk kedua MK (Budi belum punya KRS)
    res_ambil_algoritma = validator.validate(
        KRSContext(nim=mahasiswa_budi.nim, semester="20251", existing=[], new_course=algoritma, db=db)
    )
    res_ambil_struktur_data = validator.validate(
        KRSContext(nim=mahasiswa_budi.nim, semester="20251", existing=[], new_course=struktur_data, db=db)
    )

    # Assert: Struktur Data punya prasyarat [Algoritma], Algoritma tidak punya prasyarat
    assert [mk.kode_mk for mk in struktur_data.prasyarat] == ["IF101"]
    assert [mk.kode_mk for mk in algoritma.prasyarat] == []
    assert [mk.kode_mk for mk in algoritma.dibutuhkan_oleh] == ["IF201"]

    # Algoritma boleh langsung diambil; Struktur Data wajib ditolak karena butuh Algoritma
    assert res_ambil_algoritma.ok is True
    assert res_ambil_struktur_data.ok is False
    assert "Algoritma" in res_ambil_struktur_data.message


# ==============================================================================
# 5. Tes Integritas Kontrak Chain of Responsibility & ValidationResult
# ==============================================================================


def test_validation_result_immutable_dan_build_chain_kosong() -> None:
    """Memastikan ValidationResult frozen dan build_chain([]) menolak daftar kosong."""
    # Arrange
    hasil = ValidationResult(ok=True)

    # Act & Assert
    assert hasil.ok is True
    assert hasil.message == ""
    with pytest.raises(FrozenInstanceError):
        hasil.ok = False  # type: ignore[misc]

    with pytest.raises(ValueError):
        build_chain([])


def test_prerequisite_validator_menolak_krs_historis_berstatus_draft(
    db: Session,
    skala_nilai_default,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
) -> None:
    """KRS semester lampau yang masih berstatus draft (belum approved) tidak diakui lulus."""
    # Arrange: KRS 20242 berstatus draft meski kolom nilai terisi 'A'
    krs_draft_lama = KRS(nim=mahasiswa_budi.nim, semester="20242", status=KRSStatus.DRAFT)
    krs_draft_lama.details.append(KRSDetail(kode_mk="IF101", nilai="A"))
    db.add(krs_draft_lama)
    db.commit()

    ctx = KRSContext(
        nim=mahasiswa_budi.nim,
        semester="20251",
        existing=[],
        new_course=katalog_mk["IF201"],
        db=db,
    )

    # Act
    result = PrerequisiteValidator().validate(ctx)

    # Assert
    assert result.ok is False
    assert "Algoritma" in result.message


@pytest.mark.parametrize("nilai_ilegal", ["a", "A+", "Z"])
def test_krs_detail_check_constraint_menolak_nilai_tidak_valid(
    db: Session,
    mahasiswa_budi: CalonMahasiswa,
    katalog_mk: dict[str, MataKuliah],
    nilai_ilegal: str,
) -> None:
    """CHECK constraint ck_krs_detail_nilai menolak huruf kecil atau simbol di luar A..E."""
    # Arrange
    krs = KRS(nim=mahasiswa_budi.nim, semester="20242", status=KRSStatus.APPROVED)
    krs.details.append(KRSDetail(kode_mk="IF101", nilai=nilai_ilegal))
    db.add(krs)

    # Act & Assert
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_conflict_validator_check_all_menangkap_semua_bentrok(db: Session) -> None:
    """check_all() menangkap seluruh jadwal bentrok (bukan hanya bentrok pertama)."""
    # Arrange: MK panjang 08:00-12:00 bentrok dengan 2 MK sekaligus
    mk_pagi = buat_mk("IF101", "Algoritma", 2, 1, time(8, 0), time(10, 0))
    mk_siang = buat_mk("IF102", "Basis Data", 2, 1, time(10, 0), time(12, 0))
    mk_panjang = buat_mk("IF300", "Praktikum Terpadu", 3, 1, time(8, 0), time(12, 0))
    ctx = KRSContext(
        nim="20240010001",
        semester="20251",
        existing=[mk_pagi, mk_siang],
        new_course=mk_panjang,
        db=db,
    )
    validator = ConflictValidator()

    # Act
    all_conflicts = validator.check_all(ctx)

    # Assert
    assert len(all_conflicts) == 2
    assert any("Algoritma" in r.message for r in all_conflicts)
    assert any("Basis Data" in r.message for r in all_conflicts)


def test_build_chain_menolak_instance_duplikat_dan_reset_next() -> None:
    """build_chain menolak instance duplikat dan membersihkan _next ekor rantai saat dipakai ulang."""
    # Arrange
    v_dup = DuplicateValidator()
    v_sks = SKSValidator()

    # Act & Assert: instance duplikat ditolak
    with pytest.raises(ValueError, match="duplikat"):
        build_chain([v_dup, v_dup])

    # Rangkai v_dup -> v_sks, lalu pakai ulang v_dup sebagai rantai 1 elemen saja
    build_chain([v_dup, v_sks])
    assert v_dup._next is v_sks
    build_chain([v_dup])
    assert v_dup._next is None
