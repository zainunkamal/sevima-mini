# Dokumentasi Implementasi Minggu 6: State Machine KRS, Optimistic Locking, Workflow Persetujuan, & Property-Based Testing

Dokumen ini merangkum arsitektur state machine KRS berbasis dictionary, penguncian ganda pesimis-optimis (`with_for_update` + `version_id_col`), hierarki domain exception polimorfik, workflow persetujuan (`submit`, `approve`, `revise`), hasil audit kritis 12 butir, serta seluruh bukti pengujian untuk iterasi **Minggu 6** proyek **SEVIMA Mini**.

---

## 1. Model State Machine, Optimistic Locking & Migrasi `20261220_0005`

Diimplementasikan di [app/models/krs.py](file:///home/zainun/git/istn/sevima-mini/app/models/krs.py) dan migrasi [app/alembic/versions/20261220_0005_add_krs_workflow_columns_and_log_notifikasi.py](file:///home/zainun/git/istn/sevima-mini/app/alembic/versions/20261220_0005_add_krs_workflow_columns_and_log_notifikasi.py):

- **Tabel transisi `TRANSISI`:** `(DRAFT, "mahasiswa") -> {SUBMITTED}`, `(SUBMITTED, "dosen_pa") -> {APPROVED, REVISION}`, `(REVISION, "mahasiswa") -> {SUBMITTED}`; `APPROVED` adalah status akhir tanpa transisi keluar.
- **Pemisahan `cek_transisi()` vs `transition()` & Guard `@validates("status")`:** satu-satunya cara mengubah status adalah melalui `krs.transition(target, aktor)`; mutasi langsung `krs.status = ...` ditolak dengan `TransitionError` (`409`).
- **Penguncian optimis & kolom audit pada `krs`:** `version` (`__mapper_args__ = {"version_id_col": version}`), `submitted_at`, `approved_at`, `diubah_pada` (UTC, default & onupdate), dan `catatan_revisi`.
- **Model audit & notifikasi baru:** `KRSLog` (`krs_log`, FK `krs.id ON DELETE CASCADE`) dan `Notifikasi` (`notifikasi`, FK `calon_mahasiswa.nim ON DELETE CASCADE`, `dibaca` default `False`).

### Bukti Migrasi Alembic `20261220_0005` di MySQL (`upgrade` → `current` → `downgrade -1` → `upgrade`)
![Bukti Alembic 0005 MySQL](bukti_alembic_0005_mysql.png)

---

## 2. Hierarki Exception Polimorfik & Global Handler

Diimplementasikan pada [app/services/krs_exceptions.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_exceptions.py) (bebas FastAPI/`HTTPException`) dengan satu global exception handler `@app.exception_handler(KRSError)` di [app/main.py](file:///home/zainun/git/istn/sevima-mini/app/main.py) sehingga [app/routers/krs.py](file:///home/zainun/git/istn/sevima-mini/app/routers/krs.py) murni tipis tanpa `_handle_krs_error()`.

![Bukti Hierarki Exception Polimorfik](bukti_hierarki_exception_polimorfik.png)

---

## 3. Bukti Pengujian Workflow API di Swagger UI (`/api/krs`)

1. **Submit KRS Valid (`POST /api/krs/20260010002/20251/submit` — `HTTP 200 OK`, `status: "submitted"`, `version: 2`):**
   ![Bukti Submit Sukses 200](bukti_swagger_submit_sukses_200.png)

2. **Submit Gagal Validasi Collect-All (`POST /api/krs/20260010003/20251/submit` — `HTTP 400 Bad Request`, `Total SKS 27 melebihi batas 24`):**
   ![Bukti Submit Validasi 400](bukti_swagger_submit_validasi_400.png)

3. **Edit MK Saat Status `submitted` Terkunci (`DELETE .../courses/IF101` — `HTTP 409 Conflict`, `KRSLockError`):**
   ![Bukti Edit Terkunci 409](bukti_swagger_edit_terkunci_409.png)

4. **Approve oleh Dosen Selain Dosen PA (`POST .../approve` — `HTTP 403 Forbidden`, Lapis 2 Kepemilikan):**
   ![Bukti Request Approve Dosen Lain](bukti_swagger_approve_request_dosen_lain.png)
   ![Bukti Approve Dosen Lain 403](bukti_swagger_approve_dosen_lain_403.png)

5. **Approve dengan `version` Lama / Layar Basi (`version: 1` & `version: 2` — `HTTP 409 Conflict`, `KRSLockError`):**
   ![Bukti Approve Layar Basi v1 409](bukti_swagger_approve_layar_basi_v1_409.png)
   ![Bukti Approve Layar Basi v2 409](bukti_swagger_approve_layar_basi_v2_409.png)

6. **Revise Sah oleh Dosen PA (`POST .../revise` — `HTTP 200 OK`, `status: "revision"`, `catatan_revisi` terisi):**
   ![Bukti Revise Sukses 200](bukti_swagger_revise_sukses_200.png)

7. **Approve Sah oleh Dosen PA (`POST .../approve`, `version: 4` — `HTTP 200 OK`, `status: "approved"`, `approved_at` terisi):**
   ![Bukti Approve Sukses 200](bukti_swagger_approve_sukses_200.png)

8. **Tolak Transisi Keluar dari Status Akhir `approved` (`POST .../revise` — `HTTP 409 Conflict`, `approved -> revision`):**
   ![Bukti Revise Setelah Approved 409](bukti_swagger_revise_after_approved_409.png)

---

## 4. Bukti Pengujian Otomatis (`pytest`, Hypothesis, & State Machine 32 Kombinasi)

1. **Suite Workflow, Rollback Atomicity, Optimistic Locking & API (`tests/test_krs_workflow.py` — lulus + diperluas ke 18 tes setelah audit, total proyek 215/215 passed):**
   ![Bukti Pytest KRS Workflow](bukti_pytest_krs_workflow.png)

2. **Property-Based Testing Hypothesis (`tests/test_krs_properties.py` — 1.000 contoh `SKSValidator` + 1.000 contoh `ConflictValidator` dengan pemeriksa slot-menit independen):**
   ![Bukti Hypothesis Properties](bukti_hypothesis_properties.png)

3. **Unit Test State Machine Menyeluruh Tanpa Database (`tests/test_krs_state_machine.py` — 81 passed in 1.00s: 4 sah + 28 ilegal + 48 aktor asing):**
   ![Bukti Pytest KRS State Machine](bukti_pytest_krs_state_machine.png)

---

## 5. Uji Konkurensi Skenario Rina & Layar Basi + Dokumen Arsitektur

- **Skrip Uji Konkurensi MySQL:** [scripts/test_concurrent_krs_approval.py](file:///home/zainun/git/istn/sevima-mini/scripts/test_concurrent_krs_approval.py) — terverifikasi 5/5 ronde Skenario Rina (`threading.Barrier(2)`: `add_course` vs `submit`+`approve`) + Skenario Layar Basi (`version` lama ditolak HTTP `409`, `version` terbaru berhasil HTTP `200`).
- **Dokumen Keputusan Arsitektur (ADR):** [documents/ADR-006.pdf](file:///home/zainun/git/istn/sevima-mini/documents/ADR-006.pdf)
- **PR Template (dengan Risiko & Limitasi):** [.github/PULL_REQUEST_TEMPLATE.md](file:///home/zainun/git/istn/sevima-mini/.github/PULL_REQUEST_TEMPLATE.md)
