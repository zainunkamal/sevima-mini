from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.routers.krs import router as krs_router
from app.routers.pmb import router as pmb_router
from app.services.krs_exceptions import KRSError

app = FastAPI(
    title="SEVIMA Mini - Sistem Informasi Akademik",
    description="Backend API untuk modul Penerimaan Mahasiswa Baru (PMB) dan Akademik",
    version="1.0.0",
)


# Ubah handler RequestValidationError agar merespons HTTP 400 (Bad Request)
# dengan pesan error yang ramah dan terstruktur (bukan HTTP 422 default)
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    friendly_errors = []
    for err in exc.errors():
        # Ambil nama field dari lokasi error (mengabaikan prefix 'body')
        field_loc = [str(loc) for loc in err.get("loc", []) if loc != "body"]
        field_name = " -> ".join(field_loc) if field_loc else "input"
        msg = err.get("msg", "Format data tidak valid")

        # Bersihkan prefix bawaan Pydantic v2
        if msg.startswith("Value error, "):
            msg = msg.replace("Value error, ", "")

        # Transformasi pesan agar lebih ramah bagi pengguna
        if "string_too_short" in err.get("type", ""):
            msg = f"Panjang minimal adalah {err.get('ctx', {}).get('min_length', 3)} karakter"
        elif "value_error" in err.get("type", "") and "email" in field_name:
            msg = "Format alamat email tidak valid"
        elif "string_pattern_mismatch" in err.get("type", "") and "phone" in field_name:
            msg = "Format nomor HP tidak valid (harus nomor Indonesia dengan awalan 08, 62, atau +62)"
        elif "string_pattern_mismatch" in err.get("type", "") and "semester" in field_name:
            msg = "Format semester harus 5 karakter angka (YYYY1 untuk Ganjil atau YYYY2 untuk Genap, mis. '20251')"
        elif "greater_than" in err.get("type", ""):
            msg = "Nilai harus lebih besar dari 0"

        friendly_errors.append(f"{field_name}: {msg}")

    detail_msg = (
        "Data pendaftaran yang dikirimkan tidak valid"
        if request.url.path.startswith("/api/pmb")
        else "Data permintaan yang dikirimkan tidak valid"
    )

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "detail": detail_msg,
            "errors": friendly_errors,
        },
    )


# Handler global polimorfik untuk seluruh domain exception modul KRS.
# Setiap subclass KRSError mendeklarasikan atribut integer `status_code` (400/403/404/409).
@app.exception_handler(KRSError)
async def krs_exception_handler(request: Request, exc: KRSError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": str(exc)},
    )


# Register Routers
app.include_router(pmb_router)
app.include_router(krs_router)


# Custom OpenAPI Generator: Menghapus respon bawaan 422 agar Swagger UI
# sepenuhnya selaras dengan Opsi A (Validasi Pydantic merespons HTTP 400)
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    from fastapi.openapi.utils import get_openapi

    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    for path, methods in openapi_schema.get("paths", {}).items():
        for method, spec in methods.items():
            if "responses" in spec and "422" in spec["responses"]:
                del spec["responses"]["422"]
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi


@app.get("/", tags=["Health Check"])
def root():
    return {"message": "SEVIMA Mini API is running"}
