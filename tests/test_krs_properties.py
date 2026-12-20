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

from datetime import time
from types import SimpleNamespace

from hypothesis import given, settings, strategies as st

from app.services.krs_validators import ConflictValidator, KRSContext, MAX_SKS, SKSValidator


# Strategi jadwal acak untuk ConflictValidator:
# - Hari dibatasi hanya 1..3 (Senin-Rabu) agar tabrakan jadwal sering muncul.
# - Jam mulai 07:00..17:00 kelipatan 30 menit + durasi 60..180 menit menjamin jam_mulai < jam_selesai <= 20:00.
_JADWAL_STRATEGY = st.tuples(
    st.integers(min_value=1, max_value=3),
    st.integers(min_value=14, max_value=34).map(lambda blok: blok * 30),
    st.sampled_from([60, 90, 120, 150, 180]),
)


def _menit_ke_time(total_menit: int) -> time:
    return time(hour=total_menit // 60, minute=total_menit % 60)


def _slot_waktu(mk: SimpleNamespace) -> set[tuple[int, int]]:
    """Pemeriksa independen: konversi jadwal MK menjadi himpunan slot per menit [mulai, selesai).

    Interval half-open [mulai_menit, selesai_menit) sengaja dipakai agar jadwal bersambung
    persis (mis. 08:00-10:30 dan 10:30-12:00) memiliki himpunan slot yang saling lepas,
    selaras dengan aturan irisan ketat `<` tanpa memanggil fungsi milik `ConflictValidator`.
    """
    mulai_menit = mk.jam_mulai.hour * 60 + mk.jam_mulai.minute
    selesai_menit = mk.jam_selesai.hour * 60 + mk.jam_selesai.minute
    return {(mk.hari, menit) for menit in range(mulai_menit, selesai_menit)}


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


@given(daftar_jadwal=st.lists(_JADWAL_STRATEGY, max_size=25))
@settings(max_examples=1000, deadline=None)
def test_conflict_validator_mk_diterima_bebas_bentrok_dan_penolakan_beralasan(
    daftar_jadwal: list[tuple[int, int, int]],
) -> None:
    """Invarian ConflictValidator asli diverifikasi oleh pemeriksa slot-menit independen.

    1. Properti utama: seluruh MK yang diterima tidak pernah bertumpuk 1 menit pun pada hari sama
       (`sum(len(s) for s in slots) == len(set().union(*slots))`).
    2. Properti kelengkapan penolakan: jika `ConflictValidator` menolak MK baru, maka slot waktu
       MK baru wajib beririsan dengan gabungan slot MK yang sudah diterima
       (`not slot_baru.isdisjoint(gabungan_slot)`).
    """
    validator = ConflictValidator()
    diterima: list[SimpleNamespace] = []
    slots: list[set[tuple[int, int]]] = []

    for idx, (hari, mulai_menit, durasi) in enumerate(daftar_jadwal, start=1):
        mk_baru = SimpleNamespace(
            kode_mk=f"MK{idx:03d}",
            nama=f"Mata Kuliah {idx}",
            sks=3,
            hari=hari,
            jam_mulai=_menit_ke_time(mulai_menit),
            jam_selesai=_menit_ke_time(mulai_menit + durasi),
        )
        slot_baru = _slot_waktu(mk_baru)
        gabungan_slot = set().union(*slots) if slots else set()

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
            slots.append(slot_baru)
        else:
            # Assert 2: penolakan wajib beralasan (harus ada irisan minimal 1 menit)
            assert not slot_baru.isdisjoint(gabungan_slot), (
                f"ConflictValidator menolak MK yang tidak bentrok: {mk_baru}"
            )

        # Assert 1: seluruh MK yang diterima tidak boleh saling bertumpuk 1 menit pun
        if slots:
            assert sum(len(s) for s in slots) == len(set().union(*slots))
