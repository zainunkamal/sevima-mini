"""Script untuk mengisi data awal (seeding) PMB dan KRS ke database."""

import os
import sys
from datetime import time

# Pastikan direktori root proyek berada di sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select

from app.database import SessionLocal
from app.models.krs import MataKuliah, SkalaNilai
from app.models.pmb import JalurMasuk, ProgramStudi


def seed_data() -> None:
    db = SessionLocal()
    try:
        # 1. Seed Program Studi (3 digit angka untuk generator NIM & kode huruf untuk uji validasi 400)
        prodi_list = [
            {"kode": "001", "nama": "Teknik Informatika", "fakultas": "Fakultas Teknik Industri"},
            {"kode": "002", "nama": "Sistem Informasi", "fakultas": "Fakultas Teknik Industri"},
            {"kode": "003", "nama": "Arsitektur", "fakultas": "Fakultas Teknik Sipil & Perencanaan"},
            {"kode": "004", "nama": "Teknik Elektro", "fakultas": "Fakultas Teknik Industri"},
            {"kode": "TIF", "nama": "Teknik Informatika (Kode Huruf)", "fakultas": "Fakultas Teknik Industri"},
            {"kode": "SIF", "nama": "Sistem Informasi (Kode Huruf)", "fakultas": "Fakultas Teknik Industri"},
            {"kode": "ARS", "nama": "Arsitektur (Kode Huruf)", "fakultas": "Fakultas Teknik Sipil & Perencanaan"},
            {"kode": "TEK", "nama": "Teknik Elektro (Kode Huruf)", "fakultas": "Fakultas Teknik Industri"},
        ]
        for p in prodi_list:
            if not db.scalar(select(ProgramStudi).where(ProgramStudi.kode == p["kode"])):
                db.add(ProgramStudi(**p))

        # 2. Seed Jalur Masuk
        jalur_list = ["SNBP", "SNBT", "Mandiri"]
        for j in jalur_list:
            if not db.scalar(select(JalurMasuk).where(JalurMasuk.nama == j)):
                db.add(JalurMasuk(nama=j))

        # 3. Seed Skala Nilai (A=4, B=3, C=2, D=1, E=0)
        skala_nilai_list = [
            {"huruf": "A", "bobot": 4},
            {"huruf": "B", "bobot": 3},
            {"huruf": "C", "bobot": 2},
            {"huruf": "D", "bobot": 1},
            {"huruf": "E", "bobot": 0},
        ]
        for sn in skala_nilai_list:
            if not db.get(SkalaNilai, sn["huruf"]):
                db.add(SkalaNilai(**sn))

        # 4. Seed Mata Kuliah Dummy (hari: 1=Senin .. 6=Sabtu)
        mata_kuliah_list = [
            {
                "kode_mk": "IF101",
                "nama": "Algoritma",
                "sks": 3,
                "hari": 1,
                "jam_mulai": time(8, 0),
                "jam_selesai": time(10, 30),
            },
            {
                "kode_mk": "IF102",
                "nama": "Pemrograman Dasar",
                "sks": 3,
                "hari": 1,
                "jam_mulai": time(9, 0),
                "jam_selesai": time(11, 30),
            },
            {
                "kode_mk": "IF103",
                "nama": "Logika Informatika",
                "sks": 2,
                "hari": 1,
                "jam_mulai": time(10, 30),
                "jam_selesai": time(12, 10),
            },
            {
                "kode_mk": "IF104",
                "nama": "Arsitektur Komputer",
                "sks": 3,
                "hari": 2,
                "jam_mulai": time(13, 0),
                "jam_selesai": time(15, 30),
            },
            {
                "kode_mk": "IF105",
                "nama": "Sistem Operasi",
                "sks": 3,
                "hari": 3,
                "jam_mulai": time(8, 0),
                "jam_selesai": time(10, 30),
            },
            {
                "kode_mk": "IF106",
                "nama": "Jaringan Komputer",
                "sks": 3,
                "hari": 4,
                "jam_mulai": time(13, 0),
                "jam_selesai": time(15, 30),
            },
            {
                "kode_mk": "IF107",
                "nama": "Rekayasa Perangkat Lunak",
                "sks": 3,
                "hari": 5,
                "jam_mulai": time(13, 0),
                "jam_selesai": time(15, 30),
            },
            {
                "kode_mk": "IF108",
                "nama": "Interaksi Manusia dan Komputer",
                "sks": 3,
                "hari": 6,
                "jam_mulai": time(8, 0),
                "jam_selesai": time(10, 30),
            },
            {
                "kode_mk": "KU101",
                "nama": "Bahasa Inggris Teknik",
                "sks": 2,
                "hari": 6,
                "jam_mulai": time(10, 30),
                "jam_selesai": time(12, 10),
            },
            {
                "kode_mk": "IF201",
                "nama": "Struktur Data",
                "sks": 3,
                "hari": 2,
                "jam_mulai": time(8, 0),
                "jam_selesai": time(10, 30),
            },
            {
                "kode_mk": "MT101",
                "nama": "Kalkulus 1",
                "sks": 3,
                "hari": 1,
                "jam_mulai": time(13, 0),
                "jam_selesai": time(15, 30),
            },
            {
                "kode_mk": "MT201",
                "nama": "Kalkulus 2",
                "sks": 3,
                "hari": 3,
                "jam_mulai": time(13, 0),
                "jam_selesai": time(15, 30),
            },
            {
                "kode_mk": "IF202",
                "nama": "Basis Data",
                "sks": 3,
                "hari": 4,
                "jam_mulai": time(10, 0),
                "jam_selesai": time(12, 30),
            },
            {
                "kode_mk": "MT202",
                "nama": "Statistika",
                "sks": 2,
                "hari": 5,
                "jam_mulai": time(8, 0),
                "jam_selesai": time(9, 40),
            },
        ]
        for mk_data in mata_kuliah_list:
            if not db.get(MataKuliah, mk_data["kode_mk"]):
                db.add(MataKuliah(**mk_data))

        # Flush agar semua MataKuliah tersedia di sesi sebelum menautkan prasyarat
        db.flush()

        # 5. Seed Prasyarat Mata Kuliah: (kode_mk, kode_prasyarat)
        #    Struktur Data (IF201) butuh Algoritma (IF101)
        #    Kalkulus 2 (MT201) butuh Kalkulus 1 (MT101)
        prerequisite_pairs = [
            ("IF201", "IF101"),
            ("MT201", "MT101"),
        ]
        for kode_mk, kode_prasyarat in prerequisite_pairs:
            mk = db.get(MataKuliah, kode_mk)
            prasyarat_mk = db.get(MataKuliah, kode_prasyarat)
            if mk and prasyarat_mk and prasyarat_mk not in mk.prasyarat:
                mk.prasyarat.append(prasyarat_mk)

        db.commit()
        print("Data awal (PMB, Skala Nilai, Mata Kuliah & Prasyarat) berhasil di-seed!")
    except Exception as e:
        db.rollback()
        print(f"Error seeding data: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_data()
