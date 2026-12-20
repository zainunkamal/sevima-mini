"""Solver backtracking CSP sederhana untuk fitur rekomendasi KRS.

Modul ini murni domain logic (bebas dependency FastAPI maupun HTTPException).

Formulasi Constraint Satisfaction Problem (CSP):
- Variabel : setiap kode mata kuliah unik yang diminta (wajib & pilihan) yang lolos pra-filter.
- Domain   : daftar kandidat kelas/jadwal `MataKuliah` untuk kode tersebut + pilihan `None` (lewatkan).
- Constraint:
  1. Tidak bentrok jadwal dengan irisan interval ketat `<` (jadwal bersambung diperbolehkan).
  2. Total SKS <= `MAX_SKS` (24).
  3. Prasyarat akademik terpenuhi (`prasyarat_belum_lulus_batch`).
- Objektif (leksikografis, prioritas wajib di atas pilihan):
  `(jumlah_wajib, total_sks_wajib, total_sks_keseluruhan, jumlah_mk_keseluruhan)`.
- Gatekeeper akhir: hasil kombinasi WAJIB lolos `KRSManager.validate_krs()` sebelum dikembalikan
  maupun disimpan/diterapkan ke database.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app.models.krs import KRSDetail, MataKuliah
from app.services.krs_exceptions import KRSLockError, KRSValidationError
from app.services.krs_manager import (
    KRSManager,
    STALE_VERSION_MSG,
    _PRELOADED_SUBMIT_COURSES,
)
from app.services.krs_queries import prasyarat_belum_lulus_batch
from app.services.krs_validators import ConflictValidator, MAX_SKS, NAMA_HARI


@dataclass(frozen=True)
class RecommendedCourse:
    """Satu mata kuliah yang masuk dalam kombinasi rekomendasi optimal."""

    kode_mk: str
    nama: str
    sks: int
    hari: int
    jam_mulai: object
    jam_selesai: object
    kategori: Literal["wajib", "pilihan"]


@dataclass(frozen=True)
class RejectedCourse:
    """Satu mata kuliah yang tidak dapat masuk rekomendasi beserta alasannya."""

    kode_mk: str
    nama: Optional[str]
    kategori: Literal["wajib", "pilihan"]
    alasan: str


@dataclass(frozen=True)
class KRSRecommendationResult:
    """Hasil lengkap solver rekomendasi KRS."""

    nim: str
    semester: str
    terapkan: bool
    lolos_validasi: bool
    total_sks: int
    rekomendasi: list[RecommendedCourse]
    ditolak: list[RejectedCourse]


@dataclass(frozen=True)
class _CSPVariable:
    kode_mk: str
    is_wajib: bool
    kandidat_kelas: tuple[MataKuliah, ...]
    max_sks_var: int


class KRSRecommender:
    """Solver backtracking CSP untuk merekomendasikan kombinasi mata kuliah KRS optimal."""

    def __init__(
        self,
        db: Session,
        manager: KRSManager | None = None,
        max_sks: int = MAX_SKS,
    ) -> None:
        self.db = db
        self._manager = manager if manager is not None else KRSManager(db)
        self._max_sks = max_sks

    @staticmethod
    def _normalisasi_permintaan(
        wajib: list[str],
        pilihan: list[str],
    ) -> tuple[list[str], list[str]]:
        """Membersihkan whitespace, menghapus duplikat, dan memprioritaskan kategori wajib."""
        wajib_bersih: list[str] = []
        seen_wajib: set[str] = set()
        for kode in wajib:
            k = kode.strip()
            if k and k not in seen_wajib:
                seen_wajib.add(k)
                wajib_bersih.append(k)

        pilihan_bersih: list[str] = []
        seen_pilihan: set[str] = set()
        for kode in pilihan:
            k = kode.strip()
            if k and k not in seen_wajib and k not in seen_pilihan:
                seen_pilihan.add(k)
                pilihan_bersih.append(k)

        if not wajib_bersih and not pilihan_bersih:
            raise KRSValidationError(
                "Daftar mata kuliah wajib atau pilihan tidak boleh keduanya kosong."
            )
        return wajib_bersih, pilihan_bersih

    def _muat_kandidat_per_kode(
        self,
        semua_kode: list[str],
        kandidat: list[MataKuliah] | None,
    ) -> dict[str, list[MataKuliah]]:
        """Mengelompokkan kandidat kelas/jadwal MataKuliah per kode_mk."""
        if kandidat is not None:
            sumber = [mk for mk in kandidat if mk.kode_mk in set(semua_kode)]
        else:
            sumber = list(
                self.db.scalars(
                    select(MataKuliah)
                    .where(MataKuliah.kode_mk.in_(semua_kode))
                    .order_by(MataKuliah.kode_mk.asc())
                ).all()
            )

        peta: dict[str, list[MataKuliah]] = {}
        for mk in sumber:
            peta.setdefault(mk.kode_mk, []).append(mk)
        return peta

    @staticmethod
    def _bentrok_dengan_terpilih(
        kandidat_mk: MataKuliah,
        terpilih: list[MataKuliah],
    ) -> bool:
        """Memeriksa bentrok jadwal ketat `<` memakai rumus ConflictValidator."""
        return any(
            ConflictValidator._is_overlapping(kandidat_mk, mk) for mk in terpilih
        )

    def _solve_backtracking(
        self,
        variables: list[_CSPVariable],
    ) -> list[MataKuliah]:
        """Menjalankan backtracking CSP dengan branch-and-bound untuk memaksimalkan prioritas wajib & SKS."""
        n = len(variables)
        if n == 0:
            return []

        # Suffix upper-bound untuk pruning branch-and-bound
        sisa_wajib_count = [0] * (n + 1)
        sisa_wajib_sks = [0] * (n + 1)
        sisa_total_sks = [0] * (n + 1)
        for i in range(n - 1, -1, -1):
            var = variables[i]
            sisa_wajib_count[i] = sisa_wajib_count[i + 1] + (1 if var.is_wajib else 0)
            sisa_wajib_sks[i] = sisa_wajib_sks[i + 1] + (
                var.max_sks_var if var.is_wajib else 0
            )
            sisa_total_sks[i] = sisa_total_sks[i + 1] + var.max_sks_var

        best_score: tuple[int, int, int, int] = (0, 0, 0, 0)
        best_selection: list[MataKuliah] = []
        current_selection: list[MataKuliah] = []

        def backtrack(
            idx: int,
            wajib_cnt: int,
            wajib_sks: int,
            total_sks: int,
        ) -> None:
            nonlocal best_score, best_selection

            # Pruning: cek apakah batas atas cabang ini masih mungkin melampaui best_score
            max_wajib_cnt = wajib_cnt + sisa_wajib_count[idx]
            if max_wajib_cnt < best_score[0]:
                return
            if max_wajib_cnt == best_score[0]:
                max_wajib_sks = min(self._max_sks, wajib_sks + sisa_wajib_sks[idx])
                if max_wajib_sks < best_score[1]:
                    return
                if max_wajib_sks == best_score[1]:
                    max_total_sks = min(self._max_sks, total_sks + sisa_total_sks[idx])
                    if max_total_sks < best_score[2]:
                        return

            if idx == n:
                score = (wajib_cnt, wajib_sks, total_sks, len(current_selection))
                if score > best_score:
                    best_score = score
                    best_selection = list(current_selection)
                return

            var = variables[idx]

            # Cabang 1: coba setiap kandidat kelas/jadwal untuk variabel ini terlebih dahulu
            for kelas in var.kandidat_kelas:
                if total_sks + kelas.sks > self._max_sks:
                    continue
                if self._bentrok_dengan_terpilih(kelas, current_selection):
                    continue

                current_selection.append(kelas)
                backtrack(
                    idx + 1,
                    wajib_cnt + (1 if var.is_wajib else 0),
                    wajib_sks + (kelas.sks if var.is_wajib else 0),
                    total_sks + kelas.sks,
                )
                current_selection.pop()

            # Cabang 2: lewati variabel ini (None)
            backtrack(idx + 1, wajib_cnt, wajib_sks, total_sks)

        backtrack(0, 0, 0, 0)
        return best_selection

    def _alasan_tidak_terpilih(
        self,
        kandidat_kelas: list[MataKuliah],
        terpilih: list[MataKuliah],
        total_sks_terpilih: int,
    ) -> str:
        """Menghasilkan penjelasan spesifik mengapa sebuah MK layak gagal masuk solusi optimal."""
        alasan_unik: list[str] = []

        for kelas in kandidat_kelas:
            bentrok_dengan = [
                mk for mk in terpilih if ConflictValidator._is_overlapping(kelas, mk)
            ]
            if bentrok_dengan:
                nama_hari = NAMA_HARI.get(kelas.hari, f"Hari {kelas.hari}")
                daftar_tabrakan = ", ".join(
                    f"{mk.nama} ({mk.jam_mulai:%H:%M}-{mk.jam_selesai:%H:%M})"
                    for mk in bentrok_dengan
                )
                pesan = (
                    f"Jadwal bentrok pada hari {nama_hari} "
                    f"({kelas.jam_mulai:%H:%M}-{kelas.jam_selesai:%H:%M}) "
                    f"dengan {daftar_tabrakan}"
                )
                if pesan not in alasan_unik:
                    alasan_unik.append(pesan)

            if total_sks_terpilih + kelas.sks > self._max_sks:
                pesan_sks = (
                    f"Total SKS {total_sks_terpilih + kelas.sks} melebihi batas "
                    f"{self._max_sks}"
                )
                if pesan_sks not in alasan_unik:
                    alasan_unik.append(pesan_sks)

        if alasan_unik:
            return "; ".join(alasan_unik)
        return (
            "Tidak terpilih karena kombinasi jadwal lain menghasilkan prioritas mata kuliah "
            "wajib atau total SKS yang lebih optimal."
        )

    def _verifikasi_dengan_krs_manager(
        self,
        nim: str,
        semester: str,
        terpilih: list[MataKuliah],
    ) -> None:
        """Memastikan kombinasi hasil CSP lolos `KRSManager.validate_krs()` sebagai pengambil keputusan akhir."""
        token = _PRELOADED_SUBMIT_COURSES.set(terpilih)
        try:
            errors = self._manager.validate_krs(nim, semester)
        finally:
            _PRELOADED_SUBMIT_COURSES.reset(token)

        if errors:
            ringkasan = "; ".join(
                f"[{err['kode_mk']}] {err['message']}" for err in errors
            )
            raise KRSValidationError(
                f"Rekomendasi ditolak oleh KRSManager.validate_krs ({len(errors)} kesalahan): "
                f"{ringkasan}"
            )

    def _terapkan_ke_krs(
        self,
        nim: str,
        semester: str,
        terpilih: list[MataKuliah],
    ) -> None:
        """Menyimpan rekomendasi ke KRS secara atomik dan memverifikasi ulang via `validate_krs()` sebelum commit."""
        try:
            krs = self._manager._krs_terkunci(nim, semester, create_if_missing=True)
            self._manager._pastikan_status_dapat_diubah(krs)

            existing_details = list(
                self.db.scalars(
                    select(KRSDetail)
                    .where(KRSDetail.krs_id == krs.id)
                    .with_for_update()
                ).all()
            )
            existing_codes = {d.kode_mk for d in existing_details}
            target_codes = {mk.kode_mk for mk in terpilih}

            # Sinkronkan detail KRS agar tepat sesuai kombinasi rekomendasi
            for detail in existing_details:
                if detail.kode_mk not in target_codes:
                    self.db.delete(detail)
            for mk in terpilih:
                if mk.kode_mk not in existing_codes:
                    self.db.add(KRSDetail(krs_id=krs.id, kode_mk=mk.kode_mk))

            self.db.flush()

            # Gatekeeper akhir wajib: panggil KRSManager.validate_krs() pada state DB sebelum commit
            errors = self._manager.validate_krs(nim, semester)
            if errors:
                ringkasan = "; ".join(
                    f"[{err['kode_mk']}] {err['message']}" for err in errors
                )
                raise KRSValidationError(
                    f"Penerapan rekomendasi dibatalkan karena gagal KRSManager.validate_krs: "
                    f"{ringkasan}"
                )

            self._manager._sentuh_versi_krs(krs)
            self.db.commit()
        except StaleDataError as exc:
            self.db.rollback()
            raise KRSLockError(STALE_VERSION_MSG) from exc
        except Exception:
            self.db.rollback()
            raise

    def recommend(
        self,
        nim: str,
        semester: str,
        wajib: list[str],
        pilihan: list[str],
        *,
        kandidat: list[MataKuliah] | None = None,
        terapkan: bool = False,
    ) -> KRSRecommendationResult:
        """Menghitung kombinasi rekomendasi KRS optimal dan memverifikasinya via `KRSManager.validate_krs()`."""
        # 1. Pastikan NIM mahasiswa valid & terdaftar
        self._manager._pastikan_mahasiswa_ber_nim(nim)

        # 2. Normalisasi daftar wajib & pilihan (wajib diprioritaskan jika ada duplikat)
        wajib_list, pilihan_list = self._normalisasi_permintaan(wajib, pilihan)
        kategori_map: dict[str, Literal["wajib", "pilihan"]] = {
            kode: "wajib" for kode in wajib_list
        }
        for kode in pilihan_list:
            kategori_map[kode] = "pilihan"
        semua_kode = wajib_list + pilihan_list

        # 3. Ambil kandidat kelas/jadwal dari database (1 query) atau gunakan kandidat injeksi
        kandidat_map = self._muat_kandidat_per_kode(semua_kode, kandidat)

        ditolak_map: dict[str, RejectedCourse] = {}
        kode_ada_di_katalog: list[str] = []
        for kode in semua_kode:
            if kode not in kandidat_map:
                ditolak_map[kode] = RejectedCourse(
                    kode_mk=kode,
                    nama=None,
                    kategori=kategori_map[kode],
                    alasan=f"Mata kuliah dengan kode '{kode}' tidak ditemukan di katalog.",
                )
            else:
                kode_ada_di_katalog.append(kode)

        # 4. Pra-filter prasyarat dalam 1 query batch (NOT EXISTS, bobot >= 2, status='approved')
        unmet_prereqs = prasyarat_belum_lulus_batch(
            db=self.db,
            nim=nim,
            semester_aktif=semester,
            kode_mk_list=kode_ada_di_katalog,
        )

        csp_variables: list[_CSPVariable] = []
        for kode in kode_ada_di_katalog:
            kurang = unmet_prereqs.get(kode, [])
            daftar_kelas = kandidat_map[kode]
            if kurang:
                ditolak_map[kode] = RejectedCourse(
                    kode_mk=kode,
                    nama=daftar_kelas[0].nama,
                    kategori=kategori_map[kode],
                    alasan=f"Prasyarat tidak terpenuhi: {', '.join(kurang)}",
                )
                continue

            csp_variables.append(
                _CSPVariable(
                    kode_mk=kode,
                    is_wajib=(kategori_map[kode] == "wajib"),
                    kandidat_kelas=tuple(daftar_kelas),
                    max_sks_var=max(k.sks for k in daftar_kelas),
                )
            )

        # Urutkan variabel: wajib terlebih dahulu, lalu SKS terbesar (mempercepat pruning)
        csp_variables.sort(
            key=lambda v: (0 if v.is_wajib else 1, -v.max_sks_var, v.kode_mk)
        )

        # 5. Jalankan backtracking CSP untuk menemukan kombinasi optimal
        terpilih = self._solve_backtracking(csp_variables)
        terpilih.sort(
            key=lambda mk: (0 if kategori_map[mk.kode_mk] == "wajib" else 1, mk.kode_mk)
        )
        terpilih_codes = {mk.kode_mk for mk in terpilih}
        total_sks = sum(mk.sks for mk in terpilih)

        # 6. Susun alasan untuk MK layak yang tidak masuk solusi optimal
        for kode in kode_ada_di_katalog:
            if kode in terpilih_codes or kode in ditolak_map:
                continue
            daftar_kelas = kandidat_map[kode]
            alasan = self._alasan_tidak_terpilih(daftar_kelas, terpilih, total_sks)
            ditolak_map[kode] = RejectedCourse(
                kode_mk=kode,
                nama=daftar_kelas[0].nama,
                kategori=kategori_map[kode],
                alasan=alasan,
            )

        # 7. Aturan wajib: validasi akhir melalui KRSManager.validate_krs()
        if terapkan:
            self._terapkan_ke_krs(nim, semester, terpilih)
        else:
            self._verifikasi_dengan_krs_manager(nim, semester, terpilih)

        rekomendasi_out = [
            RecommendedCourse(
                kode_mk=mk.kode_mk,
                nama=mk.nama,
                sks=mk.sks,
                hari=mk.hari,
                jam_mulai=mk.jam_mulai,
                jam_selesai=mk.jam_selesai,
                kategori=kategori_map[mk.kode_mk],
            )
            for mk in terpilih
        ]
        ditolak_out = [ditolak_map[kode] for kode in semua_kode if kode in ditolak_map]

        return KRSRecommendationResult(
            nim=nim,
            semester=semester,
            terapkan=terapkan,
            lolos_validasi=True,
            total_sks=total_sks,
            rekomendasi=rekomendasi_out,
            ditolak=ditolak_out,
        )


__all__ = [
    "RecommendedCourse",
    "RejectedCourse",
    "KRSRecommendationResult",
    "KRSRecommender",
]
