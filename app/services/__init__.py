from app.services.krs_manager import (
    CourseNotFoundError,
    KRSError,
    KRSManager,
    KRSNotFoundError,
    KRSStatusError,
    KRSValidationError,
)
from app.services.krs_queries import (
    PRASYARAT_BELUM_LULUS_SQL,
    prasyarat_belum_lulus,
    prasyarat_belum_lulus_batch,
    prasyarat_belum_lulus_raw,
)
from app.services.krs_validators import (
    MAX_SKS,
    ConflictValidator,
    DuplicateValidator,
    KRSContext,
    PrerequisiteValidator,
    SKSValidator,
    ValidationResult,
    Validator,
    build_chain,
    create_default_krs_validators,
)

_PMB_EXPORTS = {
    "PMBService",
    "register_calon_mahasiswa",
    "generate_nim",
    "approve_calon_mahasiswa",
    "reject_calon_mahasiswa",
    "NimLimitExceededError",
}


def __getattr__(name: str):
    # Lazy import modul PMB agar import submodule murni (krs_queries, krs_validators)
    # tidak menarik dependency FastAPI/HTTP secara transitif.
    if name in _PMB_EXPORTS:
        from app.services import pmb

        return getattr(pmb, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "PMBService",
    "register_calon_mahasiswa",
    "generate_nim",
    "approve_calon_mahasiswa",
    "reject_calon_mahasiswa",
    "NimLimitExceededError",
    "PRASYARAT_BELUM_LULUS_SQL",
    "prasyarat_belum_lulus",
    "prasyarat_belum_lulus_raw",
    "prasyarat_belum_lulus_batch",
    "KRSError",
    "KRSNotFoundError",
    "KRSStatusError",
    "KRSValidationError",
    "CourseNotFoundError",
    "KRSManager",
    "MAX_SKS",
    "ValidationResult",
    "KRSContext",
    "Validator",
    "DuplicateValidator",
    "SKSValidator",
    "PrerequisiteValidator",
    "ConflictValidator",
    "build_chain",
    "create_default_krs_validators",
]
