"""Skema Pydantic v2 (request/response DTO) untuk modul Kartu Rencana Studi (KRS)."""

from datetime import time
import re
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator

from app.models.krs import KRSStatus


class AddCourseRequest(BaseModel):
    """Payload request untuk menambahkan satu mata kuliah ke KRS mahasiswa."""

    nim: str = Field(
        ...,
        min_length=1,
        max_length=20,
        description="Nomor Induk Mahasiswa (NIM) yang sudah diterbitkan",
        examples=["20240010001"],
    )
    semester: str = Field(
        ...,
        min_length=5,
        max_length=5,
        description="Kode semester 5 karakter (YYYY1=Ganjil, YYYY2=Genap, mis. '20251')",
        examples=["20251"],
    )
    kode_mk: str = Field(
        ...,
        min_length=1,
        max_length=10,
        description="Kode mata kuliah yang akan ditambahkan ke KRS",
        examples=["IF101"],
    )

    @field_validator("nim", "semester", "kode_mk", mode="before")
    @classmethod
    def strip_whitespace(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("semester")
    @classmethod
    def validate_semester_format(cls, value: str) -> str:
        if not re.fullmatch(r"\d{4}[12]", value):
            raise ValueError(
                "Format semester harus 5 karakter angka (YYYY1 untuk Ganjil atau YYYY2 untuk Genap, mis. '20251')"
            )
        return value


class MataKuliahOut(BaseModel):
    """Representasi ringkas data mata kuliah pada detail KRS."""

    kode_mk: str
    nama: str
    sks: int
    hari: int
    jam_mulai: time
    jam_selesai: time

    model_config = ConfigDict(from_attributes=True)


class KRSDetailOut(BaseModel):
    """Output satu baris mata kuliah di dalam KRS."""

    id: int
    krs_id: int
    kode_mk: str
    nilai: Optional[str] = None
    mata_kuliah: Optional[MataKuliahOut] = None

    model_config = ConfigDict(from_attributes=True)


class KRSOut(BaseModel):
    """Output lengkap isi KRS mahasiswa pada satu semester beserta total SKS."""

    id: int
    nim: str
    semester: str
    status: KRSStatus
    dosen_pa: Optional[str] = None
    details: list[KRSDetailOut] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)

    @computed_field
    @property
    def total_sks(self) -> int:
        """Total SKS seluruh mata kuliah yang tercantum pada KRS ini."""
        return sum(
            detail.mata_kuliah.sks
            for detail in self.details
            if detail.mata_kuliah is not None
        )


class KRSValidationIssueOut(BaseModel):
    """Satu item pelanggaran aturan validasi pada mata kuliah tertentu di KRS."""

    kode_mk: str
    nama_mk: str
    validator: str
    message: str


class KRSValidationReportOut(BaseModel):
    """Laporan validasi menyeluruh (mode collect-all) sebelum submit KRS."""

    nim: str
    semester: str
    valid: bool
    total_errors: int
    errors: list[KRSValidationIssueOut] = Field(default_factory=list)
