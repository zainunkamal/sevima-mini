#!/usr/bin/env python3
"""
Skrip Pengujian Konkurensi Manual: Penambahan Mata Kuliah KRS Paralel (Row-Lock FOR UPDATE).

Tujuan:
- Menyiapkan mahasiswa dummy "Budi" untuk semester "20251" dengan kondisi awal KRS tepat 21 SKS.
- Menembakkan 2 request POST /api/krs/courses secara serentak pada milidetik yang sama
  menggunakan threading dan threading.Barrier untuk 2 mata kuliah berbeda berbobot 3 SKS
  (default: IF202 Basis Data 3 SKS & IF107 Rekayasa Perangkat Lunak 3 SKS).
- Mengulangi pengujian selama beberapa ronde (default: 5 ronde) dan memverifikasi otomatis:
  1. Tepat 1 request berhasil (HTTP 201/200) dan 1 request ditolak (HTTP 400)
     dengan pesan "Total SKS 27 melebihi batas 24".
  2. Total SKS akhir di database TIDAK PERNAH melebihi 24.
"""

import argparse
import sys
import threading
import time
import uuid
from typing import Dict, List, Optional

import requests

# Konfigurasi Default
DEFAULT_BASE_URL = "http://127.0.0.1:8000"
DEFAULT_SEMESTER = "20251"
DEFAULT_ROUNDS = 5
EXPECTED_REJECTION_MESSAGE = "Total SKS 27 melebihi batas 24"

# 8 mata kuliah dasar dari app/seed.py (bebas prasyarat & bebas bentrok) = tepat 21 SKS:
#   3 + 2 + 3 + 3 + 3 + 3 + 2 + 2 = 21 SKS
INITIAL_21_SKS_COURSES: List[str] = [
    "IF101",  # Algoritma (3 SKS, Senin 08:00-10:30)
    "IF103",  # Logika Informatika (2 SKS, Senin 10:30-12:10)
    "MT101",  # Kalkulus 1 (3 SKS, Senin 13:00-15:30)
    "IF104",  # Arsitektur Komputer (3 SKS, Selasa 13:00-15:30)
    "IF105",  # Sistem Operasi (3 SKS, Rabu 08:00-10:30)
    "IF106",  # Jaringan Komputer (3 SKS, Kamis 13:00-15:30)
    "MT202",  # Statistika (2 SKS, Jumat 08:00-09:40)
    "KU101",  # Bahasa Inggris Teknik (2 SKS, Sabtu 10:30-12:10)
]

# 2 mata kuliah target uji balapan (masing-masing 3 SKS, bebas prasyarat & bebas bentrok)
DEFAULT_COURSE_A = "IF202"  # Basis Data (3 SKS, Kamis 10:00-12:30)
DEFAULT_COURSE_B = "IF107"  # Rekayasa Perangkat Lunak (3 SKS, Jumat 13:00-15:30)


def buat_mahasiswa_budi(base_url: str, prodi_id: int, jalur_id: int) -> str:
    """Mendaftarkan & menyetujui mahasiswa dummy 'Budi' melalui modul PMB untuk memperoleh NIM."""
    unique_suffix = uuid.uuid4().hex[:6]
    random_digits = "".join(str(int(c, 16) % 10) for c in unique_suffix)
    phone_number = f"08123{random_digits}".ljust(12, "0")[:12]

    register_url = f"{base_url.rstrip('/')}/api/pmb/register"
    payload = {
        "nama_lengkap": f"Budi Concurrency {unique_suffix}",
        "email": f"budi.krs.{unique_suffix}@example.com",
        "phone": phone_number,
        "tanggal_lahir": "2005-08-17",
        "alamat": "Jl. Lenteng Agung No. 10, Jakarta Selatan",
        "program_studi_id": prodi_id,
        "jalur_masuk_id": jalur_id,
    }
    resp_reg = requests.post(register_url, json=payload, timeout=10)
    if resp_reg.status_code != 201:
        raise RuntimeError(
            f"Gagal mendaftarkan mahasiswa Budi ({resp_reg.status_code}): {resp_reg.text}"
        )

    calon_id = resp_reg.json()["id"]
    approve_url = f"{base_url.rstrip('/')}/api/pmb/approve/{calon_id}"
    resp_app = requests.put(approve_url, timeout=10)
    if resp_app.status_code != 200:
        raise RuntimeError(
            f"Gagal menyetujui pendaftaran Budi ({resp_app.status_code}): {resp_app.text}"
        )

    nim = resp_app.json().get("nim")
    if not nim:
        raise RuntimeError("NIM tidak ditemukan pada respons approval Budi.")
    return nim


def ambil_krs(base_url: str, nim: str, semester: str) -> Optional[Dict]:
    """Mengambil isi KRS saat ini beserta total_sks dari GET /api/krs/{nim}/{semester}."""
    url = f"{base_url.rstrip('/')}/api/krs/{nim}/{semester}"
    resp = requests.get(url, timeout=10)
    if resp.status_code == 404:
        return None
    if resp.status_code != 200:
        raise RuntimeError(f"Gagal membaca KRS ({resp.status_code}): {resp.text}")
    return resp.json()


def siapkan_krs_21_sks(
    base_url: str,
    nim: str,
    semester: str,
    course_a: str,
    course_b: str,
) -> int:
    """Mengisi kondisi awal KRS Budi hingga tepat 21 SKS (dan membersihkan MK uji jika ada)."""
    krs_awal = ambil_krs(base_url, nim, semester)
    existing_codes = (
        {d["kode_mk"] for d in krs_awal.get("details", [])} if krs_awal else set()
    )

    # Pastikan kedua MK target race belum ada di KRS
    for kode_race in (course_a, course_b):
        if kode_race in existing_codes:
            del_url = f"{base_url.rstrip('/')}/api/krs/{nim}/{semester}/courses/{kode_race}"
            resp_del = requests.delete(del_url, timeout=10)
            if resp_del.status_code != 204:
                raise RuntimeError(
                    f"Gagal membersihkan MK uji {kode_race} ({resp_del.status_code}): {resp_del.text}"
                )
            existing_codes.discard(kode_race)

    # Tambahkan 8 mata kuliah dasar hingga total 21 SKS
    add_url = f"{base_url.rstrip('/')}/api/krs/courses"
    for kode_mk in INITIAL_21_SKS_COURSES:
        if kode_mk in existing_codes:
            continue
        resp = requests.post(
            add_url,
            json={"nim": nim, "semester": semester, "kode_mk": kode_mk},
            timeout=10,
        )
        if resp.status_code not in (200, 201):
            raise RuntimeError(
                f"Gagal menambahkan MK awal {kode_mk} ({resp.status_code}): {resp.text}"
            )

    krs_siap = ambil_krs(base_url, nim, semester)
    if krs_siap is None:
        raise RuntimeError("KRS tidak ditemukan setelah persiapan 21 SKS.")
    total_sks = int(krs_siap["total_sks"])
    if total_sks != 21:
        raise RuntimeError(
            f"Kondisi awal KRS diharapkan tepat 21 SKS, tetapi terbaca {total_sks} SKS. "
            "Gunakan mahasiswa baru (tanpa --nim) atau pastikan data seed 21 SKS sesuai."
        )
    return total_sks


def add_course_worker(
    base_url: str,
    nim: str,
    semester: str,
    kode_mk: str,
    barrier: threading.Barrier,
    results_list: List[Dict],
    lock: threading.Lock,
    worker_label: str,
) -> None:
    """Worker thread yang menunggu di Barrier lalu menembak POST /api/krs/courses serentak."""
    url = f"{base_url.rstrip('/')}/api/krs/courses"
    payload = {"nim": nim, "semester": semester, "kode_mk": kode_mk}

    # Sinkronisasi garis start agar kedua request meluncur pada milidetik yang sama
    barrier.wait()

    start_time = time.perf_counter()
    try:
        resp = requests.post(url, json=payload, timeout=15)
        duration_ms = (time.perf_counter() - start_time) * 1000
        try:
            body = resp.json()
        except ValueError:
            body = {"detail": resp.text}
        record = {
            "worker": worker_label,
            "kode_mk": kode_mk,
            "status_code": resp.status_code,
            "body": body,
            "duration_ms": duration_ms,
        }
    except Exception as exc:
        duration_ms = (time.perf_counter() - start_time) * 1000
        record = {
            "worker": worker_label,
            "kode_mk": kode_mk,
            "status_code": 0,
            "body": {"detail": str(exc)},
            "duration_ms": duration_ms,
        }

    with lock:
        results_list.append(record)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Uji Konkurensi KRS: 2 Request Paralel +3 SKS pada KRS 21 SKS (Batas 24 SKS)."
    )
    parser.add_argument(
        "--url",
        default=DEFAULT_BASE_URL,
        help=f"Base URL server API (default: {DEFAULT_BASE_URL})",
    )
    parser.add_argument(
        "--nim",
        default=None,
        help="NIM mahasiswa Budi eksisting (opsional; jika kosong akan dibuat otomatis lewat PMB)",
    )
    parser.add_argument(
        "--semester",
        default=DEFAULT_SEMESTER,
        help=f"Kode semester 5 karakter (default: {DEFAULT_SEMESTER})",
    )
    parser.add_argument(
        "--rounds",
        type=int,
        default=DEFAULT_ROUNDS,
        help=f"Jumlah ronde uji paralel (default: {DEFAULT_ROUNDS})",
    )
    parser.add_argument(
        "--prodi-id",
        type=int,
        default=1,
        help="ID Program Studi untuk pembuatan mahasiswa dummy Budi (default: 1)",
    )
    parser.add_argument(
        "--jalur-id",
        type=int,
        default=1,
        help="ID Jalur Masuk untuk pembuatan mahasiswa dummy Budi (default: 1)",
    )
    parser.add_argument(
        "--course-a",
        default=DEFAULT_COURSE_A,
        help=f"Kode MK 3 SKS pertama untuk race (default: {DEFAULT_COURSE_A} - Basis Data)",
    )
    parser.add_argument(
        "--course-b",
        default=DEFAULT_COURSE_B,
        help=f"Kode MK 3 SKS kedua untuk race (default: {DEFAULT_COURSE_B} - Rekayasa Perangkat Lunak)",
    )

    args = parser.parse_args()
    base_url = args.url
    semester = args.semester
    rounds = args.rounds
    course_a = args.course_a
    course_b = args.course_b

    print("=" * 88)
    print("🚀 PENGUJIAN KONKURENSI KRS: RACE CONDITION BATAS 24 SKS (SELECT ... FOR UPDATE)")
    print("=" * 88)
    print(f"Target Base URL  : {base_url}")
    print(f"Semester         : {semester}")
    print(f"Jumlah Ronde     : {rounds} ronde (2 request paralel per ronde)")
    print(f"Pasangan MK Uji  : {course_a} (3 SKS) vs {course_b} (3 SKS) pada kondisi awal 21 SKS")
    print("=" * 88)

    # 0. Pengecekan Konektivitas Server
    try:
        health_resp = requests.get(f"{base_url.rstrip('/')}/", timeout=5)
        if health_resp.status_code != 200:
            print(f"⚠️  Peringatan: Health check merespons HTTP {health_resp.status_code}")
    except Exception as exc:
        print(f"❌ ERROR: Tidak dapat terhubung ke server di {base_url}: {exc}")
        print("   Jalankan server terlebih dahulu, mis.: uvicorn app.main:app --workers 4")
        sys.exit(1)

    # 1. Siapkan Mahasiswa Budi & KRS 21 SKS
    print("\n[Langkah 1] Menyiapkan mahasiswa dummy 'Budi' dan kondisi awal KRS 21 SKS...")
    try:
        if args.nim:
            nim = args.nim
            print(f"  ✓ Menggunakan NIM eksisting : {nim}")
        else:
            nim = buat_mahasiswa_budi(base_url, args.prodi_id, args.jalur_id)
            print(f"  ✓ Mahasiswa Budi terdaftar & approved dengan NIM : {nim}")

        total_sks_awal = siapkan_krs_21_sks(base_url, nim, semester, course_a, course_b)
        print(f"  ✓ Kondisi awal KRS Budi ({semester}) terverifikasi : {total_sks_awal} SKS")
    except Exception as exc:
        print(f"  ❌ Gagal menyiapkan kondisi awal: {exc}")
        sys.exit(1)

    # 2. Eksekusi N Ronde Paralel dengan threading.Barrier(2)
    print(f"\n[Langkah 2] Menembakkan {rounds} ronde paralel (21 SKS + 3 SKS vs + 3 SKS)...")
    print("-" * 88)
    print(
        f"{'Ronde':<6} | {'Worker':<10} | {'MK':<7} | {'HTTP':<5} | {'Latency':<9} | {'Hasil / Detail'}"
    )
    print("-" * 88)

    all_rounds_passed = True
    max_observed_sks = 0
    failure_reasons: List[str] = []

    for round_idx in range(1, rounds + 1):
        barrier = threading.Barrier(2)
        round_results: List[Dict] = []
        results_lock = threading.Lock()

        t_a = threading.Thread(
            target=add_course_worker,
            args=(base_url, nim, semester, course_a, barrier, round_results, results_lock, "Worker-A"),
        )
        t_b = threading.Thread(
            target=add_course_worker,
            args=(base_url, nim, semester, course_b, barrier, round_results, results_lock, "Worker-B"),
        )

        t_a.start()
        t_b.start()
        t_a.join()
        t_b.join()

        # Urutkan tampilan Worker-A lalu Worker-B
        round_results.sort(key=lambda item: item["worker"])
        for r in round_results:
            if r["status_code"] in (200, 201):
                detail_msg = f"BERHASIL masuk KRS (id={r['body'].get('id')})"
            else:
                detail_msg = str(r["body"].get("detail", r["body"]))
            print(
                f"{round_idx:<6} | {r['worker']:<10} | {r['kode_mk']:<7} | "
                f"{r['status_code']:<5} | {r['duration_ms']:>6.1f} ms | {detail_msg}"
            )

        # Verifikasi total SKS aktual di database via GET /api/krs/{nim}/{semester}
        krs_after = ambil_krs(base_url, nim, semester)
        final_sks = int(krs_after["total_sks"]) if krs_after else 0
        max_observed_sks = max(max_observed_sks, final_sks)

        succeeded = [r for r in round_results if r["status_code"] in (200, 201)]
        rejected_400 = [r for r in round_results if r["status_code"] == 400]

        round_ok = True
        if len(succeeded) != 1 or len(rejected_400) != 1:
            round_ok = False
            failure_reasons.append(
                f"Ronde {round_idx}: diharapkan tepat 1 sukses (201/200) & 1 ditolak (400), "
                f"tetapi dapat {[r['status_code'] for r in round_results]}"
            )
        else:
            reject_detail = str(rejected_400[0]["body"].get("detail", ""))
            if EXPECTED_REJECTION_MESSAGE not in reject_detail:
                round_ok = False
                failure_reasons.append(
                    f"Ronde {round_idx}: pesan penolakan '{reject_detail}' tidak memuat "
                    f"'{EXPECTED_REJECTION_MESSAGE}'"
                )

        if final_sks > 24:
            round_ok = False
            failure_reasons.append(
                f"Ronde {round_idx}: WRITE SKEW! Total SKS di DB = {final_sks} (melebihi 24)"
            )
        elif final_sks != 24:
            round_ok = False
            failure_reasons.append(
                f"Ronde {round_idx}: Total SKS akhir di DB = {final_sks} (diharapkan tepat 24)"
            )

        status_icon = "✅" if round_ok else "❌"
        print(f"  {status_icon} Akhir Ronde {round_idx}: Total SKS di DB = {final_sks} SKS")
        if not round_ok:
            all_rounds_passed = False

        # Reset ke 21 SKS sebelum ronde berikutnya dengan menghapus MK pemenang
        if round_idx < rounds:
            for win in succeeded:
                del_url = (
                    f"{base_url.rstrip('/')}/api/krs/{nim}/{semester}/courses/{win['kode_mk']}"
                )
                resp_del = requests.delete(del_url, timeout=10)
                if resp_del.status_code != 204:
                    raise RuntimeError(
                        f"Gagal reset MK pemenang {win['kode_mk']} setelah ronde {round_idx}: "
                        f"{resp_del.status_code} {resp_del.text}"
                    )
            time.sleep(0.05)

    # 3. Ringkasan Verifikasi Akhir
    print("-" * 88)
    print("\n[Langkah 3] Ringkasan Verifikasi Otomatis:")
    print(f"  Mahasiswa Uji (NIM)       : {nim} (semester {semester})")
    print(f"  Total Ronde Dieksekusi    : {rounds}")
    print(f"  Total SKS Maksimum di DB  : {max_observed_sks} SKS (batas: 24 SKS)")

    if max_observed_sks <= 24:
        print("  ✅ INVARIAN BATAS SKS     : LOLOS (Total SKS di database TIDAK PERNAH melebihi 24)")
    else:
        print(f"  ❌ INVARIAN BATAS SKS     : GAGAL (Total SKS sempat mencapai {max_observed_sks} > 24)")

    if all_rounds_passed:
        print(
            f"  ✅ KONKURENSI SERIALISASI : LOLOS (Semua {rounds} ronde: tepat 1 HTTP 201 & "
            f"1 HTTP 400 '{EXPECTED_REJECTION_MESSAGE}')"
        )
        print("=" * 88)
        print("🎉 KESIMPULAN: SELECT ... FOR UPDATE BERHASIL MENCEGAH WRITE SKEW BATAS 24 SKS!")
        sys.exit(0)
    else:
        print("  ❌ KONKURENSI SERIALISASI : GAGAL")
        for reason in failure_reasons:
            print(f"     - {reason}")
        print("=" * 88)
        print("💥 KESIMPULAN: TERDETEKSI ANOMALI KONKURENSI PADA PENAMBAHAN MK KRS.")
        sys.exit(1)


if __name__ == "__main__":
    main()
