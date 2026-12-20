"""Unit test murni (tanpa database) untuk tabel transisi state machine KRS.

Menguji secara menyeluruh seluruh 4 x 2 x 4 = 32 kombinasi (asal, aktor, tujuan)
plus aktor tak dikenal. Spesifikasi 4 transisi sah ditulis manual dari dokumen
tugas (TIDAK mengimpor `TRANSISI` dari `app/models/krs.py`) agar pengujian tidak
bersifat sirkular.
"""

import itertools

import pytest

from app.models.krs import KRS, KRSStatus, TransitionError

AKTOR_DIKENAL: list[str] = ["mahasiswa", "dosen_pa"]

# Ditulis manual langsung dari spesifikasi dokumen tugas (dilarang impor TRANSISI).
TRANSISI_SAH: frozenset[tuple[KRSStatus, str, KRSStatus]] = frozenset(
    {
        (KRSStatus.DRAFT, "mahasiswa", KRSStatus.SUBMITTED),
        (KRSStatus.SUBMITTED, "dosen_pa", KRSStatus.APPROVED),
        (KRSStatus.SUBMITTED, "dosen_pa", KRSStatus.REVISION),
        (KRSStatus.REVISION, "mahasiswa", KRSStatus.SUBMITTED),
    }
)

SEMUA_KOMBINASI: list[tuple[KRSStatus, str, KRSStatus]] = list(
    itertools.product(list(KRSStatus), AKTOR_DIKENAL, list(KRSStatus))
)
KOMBINASI_SAH: list[tuple[KRSStatus, str, KRSStatus]] = [
    kombinasi for kombinasi in SEMUA_KOMBINASI if kombinasi in TRANSISI_SAH
]
KOMBINASI_ILEGAL: list[tuple[KRSStatus, str, KRSStatus]] = [
    kombinasi for kombinasi in SEMUA_KOMBINASI if kombinasi not in TRANSISI_SAH
]


def _id_kombinasi(kombinasi: tuple[KRSStatus, str, KRSStatus]) -> str:
    asal, aktor, tujuan = kombinasi
    return f"{asal.value}--{aktor}-->{tujuan.value}"


def test_jumlah_kombinasi_state_machine_lengkap() -> None:
    """Memastikan ruang uji mencakup tepat 32 kombinasi (4 sah + 28 ilegal)."""
    assert len(SEMUA_KOMBINASI) == 32
    assert len(KOMBINASI_SAH) == 4
    assert len(KOMBINASI_ILEGAL) == 28


@pytest.mark.parametrize(
    ("asal", "aktor", "tujuan"),
    KOMBINASI_SAH,
    ids=[_id_kombinasi(k) for k in KOMBINASI_SAH],
)
def test_transisi_sah_mengubah_status_sesuai_target(
    asal: KRSStatus,
    aktor: str,
    tujuan: KRSStatus,
) -> None:
    """Ke-4 transisi sah lulus cek_transisi (tanpa mutasi) dan mengubah status via transition()."""
    # Arrange
    krs = KRS(nim="20260010001", semester="20251", status=asal)

    # Act & Assert 1: cek_transisi murni validasi, tidak memutasi status
    krs.cek_transisi(tujuan, aktor)
    assert krs.status == asal

    # Act & Assert 2: transition() mengubah status ke target
    krs.transition(tujuan, aktor)
    assert krs.status == tujuan


@pytest.mark.parametrize(
    ("asal", "aktor", "tujuan"),
    KOMBINASI_ILEGAL,
    ids=[_id_kombinasi(k) for k in KOMBINASI_ILEGAL],
)
def test_transisi_ilegal_raise_transition_error_dan_status_tidak_berubah(
    asal: KRSStatus,
    aktor: str,
    tujuan: KRSStatus,
) -> None:
    """Seluruh 28 kombinasi transisi ilegal melempar TransitionError dengan pesan jelas tanpa mutasi."""
    # Arrange
    krs = KRS(nim="20260010001", semester="20251", status=asal)

    # Act & Assert 1: cek_transisi menolak
    with pytest.raises(TransitionError) as cek_exc:
        krs.cek_transisi(tujuan, aktor)
    pesan_cek = str(cek_exc.value)
    assert asal.value in pesan_cek
    assert tujuan.value in pesan_cek
    assert krs.status == asal

    # Act & Assert 2: transition menolak dan status TIDAK berubah
    with pytest.raises(TransitionError) as tr_exc:
        krs.transition(tujuan, aktor)
    pesan_tr = str(tr_exc.value)
    assert asal.value in pesan_tr
    assert tujuan.value in pesan_tr
    assert tr_exc.value.status_code == 409
    assert krs.status == asal


@pytest.mark.parametrize("aktor_asing", ["admin", "tamu", ""])
@pytest.mark.parametrize("asal", list(KRSStatus), ids=lambda s: s.value)
@pytest.mark.parametrize("tujuan", list(KRSStatus), ids=lambda s: s.value)
def test_aktor_tak_dikenal_selalu_ditolak_transition_error(
    asal: KRSStatus,
    tujuan: KRSStatus,
    aktor_asing: str,
) -> None:
    """Aktor di luar 'mahasiswa' dan 'dosen_pa' (mis. 'admin', 'tamu') selalu ditolak TransitionError."""
    # Arrange
    krs = KRS(nim="20260010001", semester="20251", status=asal)

    # Act & Assert
    with pytest.raises(TransitionError) as exc_info:
        krs.transition(tujuan, aktor_asing)

    pesan = str(exc_info.value)
    assert asal.value in pesan
    assert tujuan.value in pesan
    assert krs.status == asal
