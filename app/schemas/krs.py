"""Skema Pydantic v2 (request/response DTO) untuk modul Kartu Rencana Studi (KRS)."""

from datetime import datetime, time
import re
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator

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


class SubmitKRSRequest(BaseModel):
    """Payload request opsional untuk pengajuan (submit) KRS oleh mahasiswa."""

    requester_nim: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=20,
        description=(
            "NIM pemohon untuk simulasi pemeriksaan kepemilikan sementara "
            "sebelum modul autentikasi/login aktif (opsional; kosongkan / null jika tidak disimulasikan)."
        ),
        examples=[None],
    )

    @field_validator("requester_nim", mode="before")
    @classmethod
    def strip_requester_nim(cls, value: Optional[str]) -> Optional[str]:
        if isinstance(value, str):
            return value.strip()
        return value


class ApproveKRSRequest(BaseModel):
    """Payload request persetujuan (approve) KRS oleh dosen PA terdaftar."""

    dosen_pa_id: str = Field(
        ...,
        min_length=1,
        max_length=20,
        description="ID/kode dosen PA yang terdaftar pada KRS mahasiswa",
        examples=["DOSEN001"],
    )
    version: int = Field(
        ...,
        ge=1,
        description="Nomor versi KRS saat halaman dibuka untuk penguncian optimis (>= 1)",
        examples=[2],
    )

    @field_validator("dosen_pa_id", mode="before")
    @classmethod
    def strip_dosen_pa_id(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip()
        return value


class ReviseKRSRequest(BaseModel):
    """Payload request permintaan revisi KRS oleh dosen PA terdaftar."""

    dosen_pa_id: str = Field(
        ...,
        min_length=1,
        max_length=20,
        description="ID/kode dosen PA yang terdaftar pada KRS mahasiswa",
        examples=["DOSEN001"],
    )
    catatan: str = Field(
        ...,
        min_length=3,
        max_length=1000,
        description="Catatan revisi wajib diisi oleh dosen PA (minimal 3 karakter non-whitespace)",
        examples=["Tambahkan mata kuliah wajib Basis Data dan perbaiki jadwal bentrok."],
    )
    version: Optional[int] = Field(
        default=None,
        ge=1,
        description="Nomor versi KRS opsional untuk penguncian optimis (jika diisi, harus >= 1)",
        examples=[2],
    )

    @field_validator("dosen_pa_id", "catatan", mode="before")
    @classmethod
    def strip_fields(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip()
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
    """Output lengkap isi KRS mahasiswa pada satu semester beserta metadata workflow dan total SKS."""

    id: int
    nim: str
    semester: str
    status: KRSStatus
    dosen_pa: Optional[str] = None
    version: int
    submitted_at: Optional[datetime] = None
    approved_at: Optional[datetime] = None
    diubah_pada: datetime
    catatan_revisi: Optional[str] = None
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


class RecommendKRSRequest(BaseModel):
    """Payload request rekomendasi kombinasi mata kuliah KRS berbasis backtracking CSP."""

    wajib: list[str] = Field(
        default_factory=list,
        description="Daftar kode mata kuliah wajib (diprioritaskan di atas pilihan)",
        examples=[["IF101", "MT101"]],
    )
    pilihan: list[str] = Field(
        default_factory=list,
        description="Daftar kode mata kuliah pilihan",
        examples=[["IF102", "IF103", "IF202"]],
    )
    terapkan: bool = Field(
        default=False,
        description=(
            "Jika true, rekomendasi yang lolos KRSManager.validate_krs langsung diterapkan "
            "ke KRS mahasiswa (hanya saat status draft/revision)."
        ),
        examples=[False],
    )

    @field_validator("wajib", "pilihan", mode="before")
    @classmethod
    def clean_course_codes(cls, value: list[str]) -> list[str]:
        if isinstance(value, list):
            return [item.strip() for item in value if isinstance(item, str) and item.strip()]
        return value

    @model_validator(mode="after")
    def validate_not_both_empty(self) -> "RecommendKRSRequest":
        if not self.wajib and not self.pilihan:
            raise ValueError(
                "Daftar mata kuliah wajib atau pilihan tidak boleh keduanya kosong"
            )
        return self


class RecommendedCourseOut(BaseModel):
    """Satu mata kuliah yang masuk kombinasi rekomendasi optimal."""

    kode_mk: str
    nama: str
    sks: int
    hari: int
    jam_mulai: time
    jam_selesai: time
    kategori: Literal["wajib", "pilihan"]

    model_config = ConfigDict(from_attributes=True)


class RejectedCourseOut(BaseModel):
    """Satu mata kuliah yang tidak dapat masuk rekomendasi beserta alasannya."""

    kode_mk: str
    nama: Optional[str] = None
    kategori: Literal["wajib", "pilihan"]
    alasan: str

    model_config = ConfigDict(from_attributes=True)


class KRSRecommendationOut(BaseModel):
    """Output lengkap rekomendasi KRS optimal beserta total SKS dan daftar MK yang tidak masuk."""

    nim: str
    semester: str
    terapkan: bool
    lolos_validasi: bool
    total_sks: int
    rekomendasi: list[RecommendedCourseOut] = Field(default_factory=list)
    ditolak: list[RejectedCourseOut] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
