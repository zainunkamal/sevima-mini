from app.services.krs_exceptions import (
    CourseNotFoundError,
    ForbiddenError,
    KRSError,
    KRSLockError,
    KRSNotFoundError,
    KRSStatusError,
    KRSValidationError,
    TransitionError,
)

_PMB_EXPORTS = {
    "PMBService",
    "register_calon_mahasiswa",
    "generate_nim",
    "approve_calon_mahasiswa",
    "reject_calon_mahasiswa",
    "NimLimitExceededError",
}

_KRS_MANAGER_EXPORTS = {
    "KRSManager",
}

_KRS_RECOMMENDER_EXPORTS = {
    "KRSRecommender",
    "KRSRecommendationResult",
    "RecommendedCourse",
    "RejectedCourse",
}

_KRS_QUERIES_EXPORTS = {
    "PRASYARAT_BELUM_LULUS_SQL",
    "prasyarat_belum_lulus",
    "prasyarat_belum_lulus_raw",
    "prasyarat_belum_lulus_batch",
}

_KRS_VALIDATORS_EXPORTS = {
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
}


def __getattr__(name: str):
    # Lazy import submodule agar `from app.services.krs_exceptions import ...`
    # dari `app/models/krs.py` bebas circular import dan tidak menarik FastAPI.
    if name in _PMB_EXPORTS:
        from app.services import pmb

        return getattr(pmb, name)
    if name in _KRS_MANAGER_EXPORTS:
        from app.services import krs_manager

        return getattr(krs_manager, name)
    if name in _KRS_RECOMMENDER_EXPORTS:
        from app.services import krs_recommender

        return getattr(krs_recommender, name)
    if name in _KRS_QUERIES_EXPORTS:
        from app.services import krs_queries

        return getattr(krs_queries, name)
    if name in _KRS_VALIDATORS_EXPORTS:
        from app.services import krs_validators

        return getattr(krs_validators, name)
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
    "KRSValidationError",
    "ForbiddenError",
    "KRSNotFoundError",
    "CourseNotFoundError",
    "TransitionError",
    "KRSLockError",
    "KRSStatusError",
    "KRSManager",
    "KRSRecommender",
    "KRSRecommendationResult",
    "RecommendedCourse",
    "RejectedCourse",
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
