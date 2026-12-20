"""Property-based testing (Hypothesis) untuk validator domain KRS.

Catatan desain (mengapa TANPA database dan TANPA fixture pytest `function`-scoped):
1. Hypothesis menjalankan 1.000 contoh acak (masing-masing hingga 40 langkah penambahan MK).
   Menjalankan logika murni `SKSValidator` di memori memakai `SimpleNamespace` (tanpa I/O
   database) membuat seluruh 1.000 contoh selesai dalam hitungan milidetik.
2. Fixture pytest berlingkup `function` (seperti fixture `db` di `conftest.py`) TIDAK
   di-reset di antara setiap contoh Hypothesis—ia hanya dibuat sekali untuk keseluruhan
   1.000 contoh—sehingga berisiko membocorkan state antar-contoh dan memicu peringatan
   `HealthCheck.function_scoped_fixture` dari Hypothesis.
"""

from types import SimpleNamespace

from hypothesis import given, settings, strategies as st

from app.services.krs_validators import KRSContext, MAX_SKS, SKSValidator


@given(daftar_sks=st.lists(st.integers(min_value=1, max_value=4), max_size=40))
@settings(max_examples=1000, deadline=None)
def test_sks_validator_tidak_pernah_melampaui_batas_dan_tidak_menolak_sembarangan(
    daftar_sks: list[int],
) -> None:
    """Invarian SKSValidator asli atas 1.000 urutan acak penambahan mata kuliah (1..4 SKS).

    Mensimulasikan mahasiswa menambahkan mata kuliah satu per satu memakai `SKSValidator` asli:
    1. Properti utama: total SKS seluruh mata kuliah yang diterima TIDAK PERNAH melebihi `MAX_SKS` (24).
    2. Properti kelengkapan penolakan: setiap penolakan (`not hasil.ok`) HANYA boleh terjadi jika
       penambahan mata kuliah tersebut memang melampaui batas (`total_sebelum + sks > MAX_SKS`),
       sehingga validator rusak yang selalu mengembalikan `ok=False` langsung tertangkap gagal.
    """
    validator = SKSValidator()
    diterima: list[SimpleNamespace] = []

    for idx, sks in enumerate(daftar_sks, start=1):
        mk_baru = SimpleNamespace(
            kode_mk=f"MK{idx:03d}",
            nama=f"Mata Kuliah {idx}",
            sks=sks,
        )
        total_sebelum = sum(m.sks for m in diterima)

        ctx = KRSContext(
            nim="20260010001",
            semester="20251",
            existing=diterima,  # type: ignore[arg-type]
            new_course=mk_baru,  # type: ignore[arg-type]
            db=None,  # type: ignore[arg-type]
        )
        hasil = validator._check(ctx)

        if hasil.ok:
            diterima.append(mk_baru)
        else:
            # Assert 2: penolakan hanya sah jika memang akan melebihi MAX_SKS
            assert total_sebelum + sks > MAX_SKS, (
                f"SKSValidator menolak secara salah saat total_sebelum={total_sebelum} "
                f"+ sks={sks} <= MAX_SKS ({MAX_SKS})"
            )

        # Assert 1: invarian utama, total SKS diterima tidak pernah melewati MAX_SKS
        assert sum(m.sks for m in diterima) <= MAX_SKS
