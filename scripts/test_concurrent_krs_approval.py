#!/usr/bin/env python3
"""
Skrip Pengujian Konkurensi Manual Minggu 6: Skenario Rina & Skenario Layar Basi.

Tujuan:
1. Skenario Rina (balapan `add_course` vs `submit` + `approve` pada KRS berstatus `revision`):
   - Menyiapkan mahasiswa dummy "Rina" dengan `dosen_pa = "DOSEN001"`, status `revision`,
     1 MK awal (`IF101`), dan mencatat `version` awalnya.
   - Menggunakan `threading.Barrier(2)` untuk menjalankan secara serentak:
     * Thread 1: `POST /api/krs/courses` (menambah MK baru `MT101` ke KRS Rina).
     * Thread 2: `POST /api/krs/{nim}/{semester}/submit` lalu
       `POST /api/krs/{nim}/{semester}/approve` (membawa `version` hasil submit).
   - Memverifikasi otomatis bahwa TIDAK PERNAH terjadi MK tak tervalidasi menyusup diam-diam
     ke KRS yang sudah `approved` (terurut aman oleh `SELECT ... FOR UPDATE`, atau `add_course`
     ditolak HTTP 409 jika datang sesudah `submit`).
2. Skenario Layar Basi (`version` lama / optimistic locking):
   - Dosen membaca `version_lama` sebelum Rina mengedit -> Rina menambah 1 MK (`version` naik)
     lalu `submit` -> dosen mencoba `approve` dengan `version_lama` -> WAJIB ditolak HTTP 409.
   - Memverifikasi status tetap `submitted`, lalu approve ulang dengan `version` terbaru berhasil 200.
"""

import argparse
import os
import sys
import threading
import time
import uuid
from typing import Any, Dict, List

import requests
import sqlalchemy as sa

# Pastikan root proyek ada di sys.path untuk akses app.database.engine (set dosen_pa)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.database import engine  # noqa: E402

DEFAULT_BASE_URL = "http://127.0.0.1:8000"
DEFAULT_SEMESTER = "20251"
DEFAULT_DOSEN_PA = "DOSEN001"
DEFAULT_ROUNDS = 5
INITIAL_COURSE = "IF101"  # Algoritma (3 SKS, Senin 08:00-10:30)
RACE_COURSE = "MT101"  # Kalkulus 1 (3 SKS, Senin 13:00-15:30, bebas bentrok & prasyarat)


def buat_mahasiswa_rina(base_url: str, prodi_id: int, jalur_id: int, label: str) -> str:
    """Mendaftarkan & menyetujui mahasiswa dummy 'Rina' via modul PMB untuk mendapatkan NIM."""
    suffix = uuid.uuid4().hex[:6]
    digits = "".join(str(int(c, 16) % 10) for c in suffix)
    phone = f"08124{digits}".ljust(12, "0")[:12]

    resp_reg = requests.post(
        f"{base_url.rstrip('/')}/api/pmb/register",
        json={
            "nama_lengkap": f"Rina {label} {suffix}",
            "email": f"rina.{label.lower()}.{suffix}@example.com",
            "phone": phone,
            "tanggal_lahir": "2005-04-21",
            "alamat": "Jl. Lenteng Agung No. 25, Jakarta Selatan",
            "program_studi_id": prodi_id,
            "jalur_masuk_id": jalur_id,
        },
        timeout=10,
    )
    if resp_reg.status_code != 201:
        raise RuntimeError(
            f"Gagal mendaftarkan Rina ({resp_reg.status_code}): {resp_reg.text}"
        )

    calon_id = resp_reg.json()["id"]
    resp_app = requests.put(
        f"{base_url.rstrip('/')}/api/pmb/approve/{calon_id}",
        timeout=10,
    )
    if resp_app.status_code != 200:
        raise RuntimeError(
            f"Gagal menyetujui Rina ({resp_app.status_code}): {resp_app.text}"
        )
    nim = resp_app.json().get("nim")
    if not nim:
        raise RuntimeError("NIM Rina tidak ditemukan pada respons approve PMB.")
    return nim


def set_dosen_pa_di_db(nim: str, semester: str, dosen_pa: str) -> None:
    """Mengisi kolom `krs.dosen_pa` langsung di DB (karena belum ada endpoint assign dosen PA)."""
    with engine.begin() as conn:
        res = conn.execute(
            sa.text(
                "UPDATE krs SET dosen_pa = :dosen WHERE nim = :nim AND semester = :sem"
            ),
            {"dosen": dosen_pa, "nim": nim, "sem": semester},
        )
        if res.rowcount != 1:
            raise RuntimeError(
                f"Gagal menetapkan dosen_pa='{dosen_pa}' untuk ({nim}, {semester}); "
                f"rowcount={res.rowcount}."
            )


def ambil_krs(base_url: str, nim: str, semester: str) -> Dict[str, Any]:
    """Mengambil data KRS saat ini via GET /api/krs/{nim}/{semester}."""
    resp = requests.get(
        f"{base_url.rstrip('/')}/api/krs/{nim}/{semester}",
        timeout=10,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"Gagal GET KRS ({resp.status_code}): {resp.text}")
    return resp.json()


def siapkan_krs_rina_revision(
    base_url: str,
    prodi_id: int,
    jalur_id: int,
    semester: str,
    dosen_pa: str,
    label: str,
) -> Dict[str, Any]:
    """Menyiapkan Rina dengan KRS berstatus `revision`, `dosen_pa` terdaftar, dan 1 MK awal."""
    nim = buat_mahasiswa_rina(base_url, prodi_id, jalur_id, label)

    # 1. Tambah 1 MK awal (membuat KRS berstatus draft)
    r_add = requests.post(
        f"{base_url.rstrip('/')}/api/krs/courses",
        json={"nim": nim, "semester": semester, "kode_mk": INITIAL_COURSE},
        timeout=10,
    )
    if r_add.status_code != 201:
        raise RuntimeError(
            f"Gagal menambah MK awal {INITIAL_COURSE} ({r_add.status_code}): {r_add.text}"
        )

    # 2. Daftarkan dosen PA pada baris KRS di database
    set_dosen_pa_di_db(nim, semester, dosen_pa)

    # 3. Transisikan draft -> submitted -> revision lewat API resmi
    r_sub = requests.post(
        f"{base_url.rstrip('/')}/api/krs/{nim}/{semester}/submit",
        json={"requester_nim": nim},
        timeout=10,
    )
    if r_sub.status_code != 200:
        raise RuntimeError(
            f"Gagal submit awal Rina ({r_sub.status_code}): {r_sub.text}"
        )

    r_rev = requests.post(
        f"{base_url.rstrip('/')}/api/krs/{nim}/{semester}/revise",
        json={
            "dosen_pa_id": dosen_pa,
            "catatan": "Silakan lengkapi mata kuliah wajib sebelum disetujui.",
            "version": r_sub.json()["version"],
        },
        timeout=10,
    )
    if r_rev.status_code != 200:
        raise RuntimeError(
            f"Gagal revise awal Rina ({r_rev.status_code}): {r_rev.text}"
        )

    krs = ambil_krs(base_url, nim, semester)
    assert krs["status"] == "revision", f"Status awal harus revision, dapat {krs['status']}"
    assert krs["dosen_pa"] == dosen_pa
    assert len(krs["details"]) == 1
    return krs


def jalankan_satu_ronde_rina(
    base_url: str,
    prodi_id: int,
    jalur_id: int,
    semester: str,
    dosen_pa: str,
    ronde: int,
) -> Dict[str, Any]:
    """Menjalankan 1 ronde balapan paralel (Thread 1: add_course vs Thread 2: submit + approve)."""
    krs_awal = siapkan_krs_rina_revision(
        base_url, prodi_id, jalur_id, semester, dosen_pa, label=f"R{ronde}"
    )
    nim = krs_awal["nim"]
    version_awal = krs_awal["version"]

    barrier = threading.Barrier(2)
    hasil: Dict[str, Any] = {}
    lock = threading.Lock()

    def thread_add_course() -> None:
        barrier.wait()
        t0 = time.perf_counter()
        resp = requests.post(
            f"{base_url.rstrip('/')}/api/krs/courses",
            json={"nim": nim, "semester": semester, "kode_mk": RACE_COURSE},
            timeout=15,
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000
        with lock:
            hasil["add_status"] = resp.status_code
            hasil["add_body"] = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else resp.text
            hasil["add_ms"] = elapsed_ms

    def thread_submit_and_approve() -> None:
        barrier.wait()
        t0 = time.perf_counter()
        resp_sub = requests.post(
            f"{base_url.rstrip('/')}/api/krs/{nim}/{semester}/submit",
            json={"requester_nim": nim},
            timeout=15,
        )
        sub_body = (
            resp_sub.json()
            if resp_sub.headers.get("content-type", "").startswith("application/json")
            else resp_sub.text
        )

        app_status = None
        app_body = None
        if resp_sub.status_code == 200:
            resp_app = requests.post(
                f"{base_url.rstrip('/')}/api/krs/{nim}/{semester}/approve",
                json={
                    "dosen_pa_id": dosen_pa,
                    "version": sub_body["version"],
                },
                timeout=15,
            )
            app_status = resp_app.status_code
            app_body = (
                resp_app.json()
                if resp_app.headers.get("content-type", "").startswith("application/json")
                else resp_app.text
            )
        elapsed_ms = (time.perf_counter() - t0) * 1000

        with lock:
            hasil["submit_status"] = resp_sub.status_code
            hasil["submit_body"] = sub_body
            hasil["approve_status"] = app_status
            hasil["approve_body"] = app_body
            hasil["flow_ms"] = elapsed_ms

    t1 = threading.Thread(target=thread_add_course, name=f"Rina-Add-R{ronde}")
    t2 = threading.Thread(target=thread_submit_and_approve, name=f"Rina-SubmitApprove-R{ronde}")
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    # Verifikasi konsistensi akhir di database
    krs_akhir = ambil_krs(base_url, nim, semester)
    val_resp = requests.get(
        f"{base_url.rstrip('/')}/api/krs/{nim}/{semester}/validate",
        timeout=10,
    )
    val_ok = val_resp.status_code == 200 and val_resp.json().get("valid") is True

    kode_akhir = sorted(d["kode_mk"] for d in krs_akhir["details"])
    kode_saat_submit = (
        sorted(d["kode_mk"] for d in hasil["submit_body"].get("details", []))
        if hasil["submit_status"] == 200 and isinstance(hasil["submit_body"], dict)
        else []
    )

    add_st = hasil["add_status"]
    sub_st = hasil["submit_status"]
    app_st = hasil["approve_status"]

    # Invarian ketat:
    # 1. Tidak ada HTTP 500.
    # 2. Jika add_course=409 (datang sesudah submit), RACE_COURSE TIDAK boleh ada di KRS akhir.
    # 3. Jika add_course=201 dan approve=200, RACE_COURSE WAJIB sudah masuk SEBELUM submit
    #    (tervalidasi oleh submit_krs) — tidak pernah menyusup diam-diam pasca-submit!
    # 4. Seluruh isi KRS akhir valid (`validate` == True).
    no_500 = all(s not in (500, 502, 503) for s in (add_st, sub_st, app_st))
    if add_st == 409:
        urutan = "submit dulu -> add 409"
        invarian_ok = (
            no_500
            and RACE_COURSE not in kode_akhir
            and krs_akhir["status"] == "approved"
            and val_ok
        )
    elif add_st == 201 and sub_st == 200 and app_st == 200:
        urutan = "add dulu -> submit+approve"
        invarian_ok = (
            no_500
            and RACE_COURSE in kode_saat_submit
            and kode_akhir == kode_saat_submit
            and krs_akhir["status"] == "approved"
            and val_ok
        )
    elif add_st == 201 and app_st == 409:
        urutan = "konflik versi -> approve 409"
        invarian_ok = no_500 and krs_akhir["status"] != "approved" and val_ok
    else:
        urutan = f"lainnya ({add_st}/{sub_st}/{app_st})"
        invarian_ok = False

    return {
        "ronde": ronde,
        "nim": nim,
        "v_awal": version_awal,
        "add_http": add_st,
        "submit_http": sub_st,
        "approve_http": app_st,
        "status_akhir": krs_akhir["status"],
        "v_akhir": krs_akhir["version"],
        "mk_akhir": ",".join(kode_akhir),
        "urutan": urutan,
        "lulus": invarian_ok,
    }


def jalankan_skenario_layar_basi(
    base_url: str,
    prodi_id: int,
    jalur_id: int,
    semester: str,
    dosen_pa: str,
) -> Dict[str, Any]:
    """Menguji skenario layar basi: approve dengan version lama WAJIB ditolak HTTP 409."""
    krs_awal = siapkan_krs_rina_revision(
        base_url, prodi_id, jalur_id, semester, dosen_pa, label="Stale"
    )
    nim = krs_awal["nim"]

    # 1. Dosen membuka halaman KRS & mencatat version lama sebelum Rina mengedit
    version_lama = krs_awal["version"]

    # 2. Rina menambah 1 MK (version naik lewat sentuh diubah_pada) lalu submit
    r_add = requests.post(
        f"{base_url.rstrip('/')}/api/krs/courses",
        json={"nim": nim, "semester": semester, "kode_mk": RACE_COURSE},
        timeout=10,
    )
    krs_pasca_add = ambil_krs(base_url, nim, semester)
    version_pasca_add = krs_pasca_add["version"]

    r_sub = requests.post(
        f"{base_url.rstrip('/')}/api/krs/{nim}/{semester}/submit",
        json={"requester_nim": nim},
        timeout=10,
    )
    version_terbaru = r_sub.json()["version"]

    # 3. Dosen mencoba approve memakai version_lama -> WAJIB 409 Conflict
    r_stale = requests.post(
        f"{base_url.rstrip('/')}/api/krs/{nim}/{semester}/approve",
        json={"dosen_pa_id": dosen_pa, "version": version_lama},
        timeout=10,
    )
    krs_pasca_stale = ambil_krs(base_url, nim, semester)

    # 4. Setelah muat ulang (pakai version_terbaru), approve berhasil 200 OK
    r_fresh = requests.post(
        f"{base_url.rstrip('/')}/api/krs/{nim}/{semester}/approve",
        json={"dosen_pa_id": dosen_pa, "version": version_terbaru},
        timeout=10,
    )
    krs_final = ambil_krs(base_url, nim, semester)

    lulus = (
        r_add.status_code == 201
        and version_pasca_add > version_lama
        and r_sub.status_code == 200
        and version_terbaru > version_pasca_add
        and r_stale.status_code == 409
        and krs_pasca_stale["status"] == "submitted"
        and r_fresh.status_code == 200
        and krs_final["status"] == "approved"
    )

    return {
        "nim": nim,
        "version_lama": version_lama,
        "version_pasca_add": version_pasca_add,
        "version_terbaru": version_terbaru,
        "approve_basi_http": r_stale.status_code,
        "approve_basi_detail": r_stale.json().get("detail", "") if r_stale.headers.get("content-type", "").startswith("application/json") else r_stale.text,
        "status_pasca_basi": krs_pasca_stale["status"],
        "approve_baru_http": r_fresh.status_code,
        "status_final": krs_final["status"],
        "lulus": lulus,
    }


def cetak_ringkasan(
    hasil_rina: List[Dict[str, Any]],
    hasil_basi: Dict[str, Any],
) -> None:
    """Menampilkan ringkasan tabel rapi untuk bukti screenshot dokumentasi."""
    print("\n" + "=" * 112)
    print("RINGKASAN UJI KONKURENSI SKENARIO RINA (add_course vs submit+approve via threading.Barrier)")
    print("=" * 112)
    header = (
        f"{'Ronde':<6} | {'NIM Rina':<12} | {'v0':<3} | {'Add':<4} | {'Sub':<4} | "
        f"{'App':<4} | {'Status':<9} | {'vEnd':<4} | {'MK Akhir':<12} | "
        f"{'Urutan Eksekusi':<27} | {'Hasil'}"
    )
    print(header)
    print("-" * 112)
    for r in hasil_rina:
        status_str = "PASS" if r["lulus"] else "FAIL"
        print(
            f"{r['ronde']:<6} | {r['nim']:<12} | {r['v_awal']:<3} | {r['add_http']:<4} | "
            f"{r['submit_http']:<4} | {str(r['approve_http']):<4} | {r['status_akhir']:<9} | "
            f"{r['v_akhir']:<4} | {r['mk_akhir']:<12} | {r['urutan']:<27} | {status_str}"
        )

    print("\n" + "=" * 112)
    print("RINGKASAN UJI SKENARIO LAYAR BASI (Optimistic Locking / version lama)")
    print("=" * 112)
    print(f"  NIM Rina              : {hasil_basi['nim']}")
    print(
        f"  Kenaikan version      : v{hasil_basi['version_lama']} (awal) -> "
        f"v{hasil_basi['version_pasca_add']} (setelah tambah {RACE_COURSE}) -> "
        f"v{hasil_basi['version_terbaru']} (setelah submit)"
    )
    print(
        f"  Approve versi lama    : HTTP {hasil_basi['approve_basi_http']} "
        f"(status tetap '{hasil_basi['status_pasca_basi']}')"
    )
    print(f"  Pesan penolakan       : {hasil_basi['approve_basi_detail']}")
    print(
        f"  Approve versi terbaru : HTTP {hasil_basi['approve_baru_http']} "
        f"(status akhir '{hasil_basi['status_final']}')"
    )
    print(f"  Status Uji Layar Basi : {'PASS' if hasil_basi['lulus'] else 'FAIL'}")
    print("=" * 112)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Uji konkurensi Skenario Rina dan Layar Basi terhadap API KRS + MySQL."
    )
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="Base URL FastAPI")
    parser.add_argument("--semester", default=DEFAULT_SEMESTER, help="Kode semester 5 digit")
    parser.add_argument("--dosen-pa", default=DEFAULT_DOSEN_PA, help="ID dosen PA terdaftar")
    parser.add_argument("--rounds", type=int, default=DEFAULT_ROUNDS, help="Jumlah ronde Skenario Rina")
    parser.add_argument("--prodi-id", type=int, default=1, help="ID Program Studi untuk register PMB")
    parser.add_argument("--jalur-id", type=int, default=1, help="ID Jalur Masuk untuk register PMB")
    args = parser.parse_args()

    print(f"Target Server  : {args.base_url}")
    print(f"Database Aktif : {engine.dialect.name}")
    print(f"Dosen PA       : {args.dosen_pa} | Semester: {args.semester} | Ronde Rina: {args.rounds}")

    hasil_rina: List[Dict[str, Any]] = []
    for ronde in range(1, args.rounds + 1):
        res = jalankan_satu_ronde_rina(
            base_url=args.base_url,
            prodi_id=args.prodi_id,
            jalur_id=args.jalur_id,
            semester=args.semester,
            dosen_pa=args.dosen_pa,
            ronde=ronde,
        )
        hasil_rina.append(res)

    hasil_basi = jalankan_skenario_layar_basi(
        base_url=args.base_url,
        prodi_id=args.prodi_id,
        jalur_id=args.jalur_id,
        semester=args.semester,
        dosen_pa=args.dosen_pa,
    )

    cetak_ringkasan(hasil_rina, hasil_basi)

    semua_lulus = all(r["lulus"] for r in hasil_rina) and hasil_basi["lulus"]
    if semua_lulus:
        print("\nKESIMPULAN: SELURUH UJI KONKURENSI SKENARIO RINA & LAYAR BASI LULUS 100%!")
        return 0
    print("\nKESIMPULAN: TERDAPAT KEGAGALAN PADA UJI KONKURENSI!")
    return 1


if __name__ == "__main__":
    sys.exit(main())
