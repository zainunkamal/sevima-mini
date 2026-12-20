"""Hierarki domain exception polimorfik untuk modul Kartu Rencana Studi (KRS).

Modul ini murni lapisan domain (bebas FastAPI maupun HTTPException) dan tidak
mengimpor model/service lain agar aman digunakan oleh `app/models/krs.py` maupun
`app/services/*` tanpa risiko circular import.

Setiap kelas exception membawa atribut integer `status_code` sehingga lapisan
transport (FastAPI global exception handler) cukup mendaftarkan satu handler
polimorfik untuk base class `KRSError`.
"""

from __future__ import annotations


class KRSError(Exception):
    """Base exception untuk seluruh kesalahan domain KRS."""

    status_code: int = 400


class KRSValidationError(KRSError):
    """Dilempar ketika validasi aturan bisnis KRS gagal (SKS, prasyarat, jadwal, duplikat)."""

    status_code: int = 400


class ForbiddenError(KRSError):
    """Dilempar ketika aktor bukan pemilik KRS atau bukan Dosen PA yang berwenang."""

    status_code: int = 403


class KRSNotFoundError(KRSError):
    """Dilempar ketika mahasiswa (NIM) atau entitas KRS tidak ditemukan."""

    status_code: int = 404


class CourseNotFoundError(KRSError):
    """Dilempar ketika mata kuliah tidak ditemukan di katalog atau di dalam KRS."""

    status_code: int = 404


class TransitionError(KRSError):
    """Dilempar ketika transisi status KRS tidak valid menurut tabel TRANSISI."""

    status_code: int = 409


class KRSLockError(KRSError):
    """Dilempar ketika KRS berstatus terkunci atau terjadi konflik versi optimis/lock."""

    status_code: int = 409


# Alias kompatibel untuk menjaga seluruh tes Minggu 5 yang menangkap KRSStatusError
# tetap lulus saat KRSManager melempar KRSLockError (status_code = 409).
KRSStatusError = KRSLockError


__all__ = [
    "KRSError",
    "KRSValidationError",
    "ForbiddenError",
    "KRSNotFoundError",
    "CourseNotFoundError",
    "TransitionError",
    "KRSLockError",
    "KRSStatusError",
]
