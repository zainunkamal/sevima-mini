# Dokumentasi Implementasi Minggu 5: Modul KRS, Chain of Responsibility, Query `NOT EXISTS` & Uji Konkurensi MySQL 24 SKS

Dokumen ini merangkum arsitektur basis data, query optimasi prasyarat, pola *Chain of Responsibility* mode ganda, orkestrasi transaksi `KRSManager`, router tipis `/api/krs`, audit kritis, serta hasil verifikasi empiris untuk iterasi **Minggu 5** proyek **SEVIMA Mini**.

---

## 1. Skema Basis Data & Migrasi Alembic Modul KRS

Model SQLAlchemy 2.0 didefinisikan di [app/models/krs.py](file:///home/zainun/git/istn/sevima-mini/app/models/krs.py) dan diekspor pada [app/models/\_\_init\_\_.py](file:///home/zainun/git/istn/sevima-mini/app/models/__init__.py):

| Tabel / Objek | Kunci & Relasi | Constraint Utama |
|---|---|---|
| `mata_kuliah` | PK `kode_mk` (`String(10)`), self-referencing `prasyarat` (`primaryjoin`: `MataKuliah.kode_mk == prerequisite.c.kode_mk`, `secondaryjoin`: `MataKuliah.kode_mk == prerequisite.c.kode_prasyarat`) | `CHECK (sks BETWEEN 1 AND 4)`, `CHECK (hari BETWEEN 1 AND 6)`, `CHECK (jam_mulai < jam_selesai)` |
| `prerequisite` | SQLAlchemy `Table` object, composite PK `(kode_mk, kode_prasyarat)`, keduanya FK ke `mata_kuliah.kode_mk` (`ON DELETE CASCADE`) | `CHECK (kode_mk <> kode_prasyarat)` |
| `krs` | PK `id`, FK `nim -> calon_mahasiswa.nim` (`ON DELETE RESTRICT`), `details` dengan `cascade="all, delete-orphan"` | `UNIQUE (nim, semester)`, `CHECK (status IN ('draft', 'submitted', 'approved', 'revision'))`, default `'draft'` |
| `krs_detail` | PK `id`, FK `krs_id -> krs.id` (`ON DELETE CASCADE`), FK `kode_mk -> mata_kuliah.kode_mk` (`ON DELETE RESTRICT`) | `UNIQUE (krs_id, kode_mk)`, `CHECK (nilai IS NULL OR nilai IN ('A', 'B', 'C', 'D', 'E'))`, covering index `ix_krs_detail_krs_mk_nilai (krs_id, kode_mk, nilai)` |
| `skala_nilai` | PK `huruf` (`String(2)`), `bobot` (`int`: A=4..E=0) | `CHECK (bobot BETWEEN 0 AND 4)` |

### Riwayat Migrasi Alembic Minggu 5
1. [20261220_0003_create_krs_tables.py](file:///home/zainun/git/istn/sevima-mini/app/alembic/versions/20261220_0003_create_krs_tables.py) (`down_revision = '20261114_0002'`): membuat 5 tabel KRS dengan `PRAGMA foreign_keys = ON` untuk SQLite dan urutan drop aman FK (`krs_detail → krs → prerequisite → skala_nilai → mata_kuliah`).
2. [20261220_0004_optimize_krs_indexes_and_constraints.py](file:///home/zainun/git/istn/sevima-mini/app/alembic/versions/20261220_0004_optimize_krs_indexes_and_constraints.py) (`down_revision = '20261220_0003'`): menghapus indeks prefix redundan (`ix_krs_nim`, `ix_krs_detail_krs_id`), menambahkan covering index `ix_krs_detail_krs_mk_nilai (krs_id, kode_mk, nilai)`, serta menambahkan `ck_krs_detail_nilai`.

Data awal `skala_nilai` (A=4..E=0), 14 mata kuliah dummy (termasuk pasangan uji bentrok `IF102`, jadwal bersambung `IF103`, dan pool 30 SKS non-bentrok), serta prasyarat (`IF201 -> IF101`, `MT201 -> MT101`) dikelola secara idempoten di [app/seed.py](file:///home/zainun/git/istn/sevima-mini/app/seed.py).

---

## 2. Query Prasyarat `NOT EXISTS` & Analisis Indeks

Diimplementasikan di [app/services/krs_queries.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_queries.py) (`prasyarat_belum_lulus`, `prasyarat_belum_lulus_raw`, dan `prasyarat_belum_lulus_batch`):
- Menggunakan 1 query tunggal (`NOT EXISTS`, bebas N+1).
- Membandingkan kelulusan melalui `skala_nilai.bobot >= 2` (minimal C), bukan perbandingan string.
- Mensyaratkan `krs.semester < :semester_aktif`, `krs.status = 'approved'`, dan `krs_detail.nilai IS NOT NULL`.
- Didukung indeks optimal: `pk_prerequisite (kode_mk, kode_prasyarat)`, `pk_mata_kuliah (kode_mk)`, `uq_krs_nim_semester (nim, semester)` (kolom `=` dulu, rentang `<` belakangan), `ix_krs_detail_krs_mk_nilai (krs_id, kode_mk, nilai)` (*covering index* / `Using index`), dan `pk_skala_nilai (huruf)`.

---

## 3. Chain of Responsibility Mode Ganda & `KRSManager`

Keputusan arsitektur lengkap terdokumentasi di **[documents/ADR-005.pdf](file:///home/zainun/git/istn/sevima-mini/documents/ADR-005.pdf)**.

- **Validator ([app/services/krs_validators.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_validators.py)):**
  - `ValidationResult` (`@dataclass(frozen=True)`), `KRSContext`, `Validator(ABC)` (`set_next`, `validate` fail-fast, `check_single`, `check_all`, `prepare_batch`, `is_krs_level`), serta konstanta tunggal `MAX_SKS = 24`.
  - Urutan rantai default: **`DuplicateValidator → SKSValidator → PrerequisiteValidator → ConflictValidator`**.
  - Rumus bentrok ketat: `hari sama AND mulai_1 < selesai_2 AND mulai_2 < selesai_1` (jadwal bersambung `11:30–11:30` tidak bentrok).
- **Orkestrator Domain ([app/services/krs_manager.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_manager.py)):**
  - Murni domain logic (tanpa `FastAPI`/`HTTPException`) dengan custom exceptions (`KRSError`, `KRSNotFoundError`, `KRSStatusError`, `KRSValidationError`, `CourseNotFoundError`).
  - `add_course()` & `remove_course()`: *atomic UPSERT* (anti Gap-Lock Deadlock InnoDB 1213) → `SELECT ... FROM krs FOR UPDATE` → penjaga status `draft`/`revision` → *current read* `SELECT krs_detail.kode_mk ... FOR UPDATE` (anti *stale MVCC snapshot* di MySQL `REPEATABLE READ`) → validasi fail-fast → mutasi → `commit()` tunggal, dilengkapi retry lock 3x dan inspeksi `IntegrityError` spesifik.
  - `validate_krs()`: mode *collect-all* bebas N+1 (jumlah query konstan = 4) menggunakan `prepare_batch()`, `check_all()`, dan evaluasi aturan agregat `is_krs_level` tepat sekali.
- **Router Tipis ([app/routers/krs.py](file:///home/zainun/git/istn/sevima-mini/app/routers/krs.py)) & Skema ([app/schemas/krs.py](file:///home/zainun/git/istn/sevima-mini/app/schemas/krs.py)):**
  - `POST /api/krs/courses` (`201`), `DELETE /api/krs/{nim}/{semester}/courses/{kode_mk}` (`204`), `GET /api/krs/{nim}/{semester}/validate` (`200`), `GET /api/krs/{nim}/{semester}` (`200`, termasuk `total_sks`).
  - Penerjemahan exception: `CourseNotFoundError`/`KRSNotFoundError` → `404`, `KRSStatusError` → `409`, `KRSValidationError` → `400`.

---

## 4. Hasil Verifikasi & Uji Konkurensi MySQL

1. **Pengujian Otomatis (`pytest`):**
   - [tests/test_krs_validators.py](file:///home/zainun/git/istn/sevima-mini/tests/test_krs_validators.py), [tests/test_krs_manager.py](file:///home/zainun/git/istn/sevima-mini/tests/test_krs_manager.py), [tests/test_api_krs.py](file:///home/zainun/git/istn/sevima-mini/tests/test_api_krs.py): **46/46 passed**.
   - Seluruh suite PMB eksisting: **68/68 passed** (**total 114/114 passed** tanpa regresi).
2. **Uji Konkurensi Multi-Worker MySQL ([scripts/test_concurrent_krs.py](file:///home/zainun/git/istn/sevima-mini/scripts/test_concurrent_krs.py)):**
   - Menembakkan 2 request paralel `POST /api/krs/courses` (+3 SKS `IF202` vs +3 SKS `IF107`) pada kondisi awal KRS Budi **21 SKS** memakai `threading.Barrier(2)` terhadap `uvicorn --workers 4` + MySQL InnoDB.
   - **Temuan sebelum perbaikan *current read*:** 4 dari 5 ronde mengalami *write skew* menjadi 27 SKS akibat *stale MVCC snapshot* pada `REPEATABLE READ`.
   - **Hasil sesudah perbaikan (`krs_detail FOR UPDATE`):** **10/10 ronde paralel lolos** — setiap ronde menghasilkan tepat 1 HTTP `201 Created` dan 1 HTTP `400 Bad Request` (`"Total SKS 27 melebihi batas 24"`), dengan total SKS akhir di database selalu tepat **24 SKS**.

### Daftar Bukti Visual Minggu 5 (Siap Diisi Screenshot)
- `bukti_alembic_upgrade_krs.png` — `alembic upgrade head` & `alembic current` (`20261220_0004 (head)`)
- `bukti_explain_sebelum_indeks.png` & `bukti_explain_sesudah_indeks.png` — perbandingan `EXPLAIN` MySQL (`ALL` vs `range`/`eq_ref` + `Using index`)
- `bukti_pytest_krs.png` — hasil `pytest -v` (46 passed KRS / 114 passed total)
- `bukti_swagger_krs_add_201.png`, `bukti_swagger_krs_error_400.png`, `bukti_swagger_krs_status_409.png`, `bukti_swagger_krs_validate_200.png` — dokumentasi Swagger UI `/api/krs`
- `bukti_uji_konkurensi_krs_mysql.png` — output terminal `python3 scripts/test_concurrent_krs.py --rounds 5` pada MySQL multi-worker
