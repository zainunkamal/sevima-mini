## Ringkasan Perubahan
<!-- Jelaskan singkat fitur/perbaikan yang dibuat pada Pull Request ini. -->
- [ ] Model & Migrasi Alembic (`20261220_0005`: `version`, `submitted_at`, `approved_at`, `diubah_pada`, `catatan_revisi`, `krs_log`, `notifikasi`)
- [ ] Hierarki domain exception polimorfik (`KRSError` 400/403/404/409) & global exception handler di `app/main.py`
- [ ] Workflow `KRSManager` (`submit_krs`, `approve_krs`, `revise_krs`) + penguncian ganda (`with_for_update` + `version_id_col`)
- [ ] Skema Pydantic v2 & 3 endpoint POST tipis (`/submit`, `/approve`, `/revise`) beserta dokumentasi OpenAPI
- [ ] Suite pengujian (workflow + rollback atomicity + Hypothesis property-based + 32 kombinasi state machine + skrip konkurensi Rina)

## Keputusan Arsitektur Terkait
- Referensi ADR: `documents/ADR-006.pdf`

## Bukti Verifikasi
- [ ] `pytest -q` lulus seluruhnya (`215 passed`)
- [ ] `pytest -v --hypothesis-show-statistics tests/test_krs_properties.py` lulus (`1.000` contoh `SKSValidator` + `1.000` contoh `ConflictValidator`)
- [ ] `pytest -v tests/test_krs_state_machine.py` lulus (`81 passed`: 4 sah + 28 ilegal + 48 aktor asing)
- [ ] Migrasi `alembic upgrade head` & `downgrade` terverifikasi pada SQLite (`render_as_batch`) tanpa menghapus `krs_detail`, serta DDL MySQL (`--sql`) valid
- [ ] 12 skenario Swagger UI berurutan terverifikasi terhadap MySQL live (termasuk isi `krs_log` & `notifikasi`)
- [ ] `scripts/test_concurrent_krs_approval.py` terhadap MySQL live lulus (Skenario Rina 5/5 ronde + Skenario Layar Basi HTTP `409`)

## Risiko dan Limitasi
<!-- Bagian ini wajib menyatakan keterbatasan implementasi saat ini secara jujur beserta rencana mitigasinya. -->
1. **Belum ada modul autentikasi & sesi pengguna (JWT/Session):**
   - `dosen_pa_id` pada `POST /api/krs/{nim}/{semester}/approve` dan `/revise` masih dikirim melalui request body klien, sementara nilai `krs.dosen_pa` terlihat di `GET /api/krs/{nim}/{semester}`. Identitas dosen belum diverifikasi secara kriptografis oleh server.
   - `requester_nim` pada `POST /api/krs/{nim}/{semester}/submit` masih bersifat opsional (`None` melewati pemeriksaan kepemilikan).
   - *Rencana mitigasi:* Mengganti parameter body tersebut dengan identitas aktor dari token autentikasi server (`Depends(get_current_user)`) saat modul Auth dibangun.
2. **Belum ada endpoint manajemen penetapan `dosen_pa`:**
   - Penetapan kolom `krs.dosen_pa` saat ini masih dilakukan di level database/seeder sebelum dosen PA dapat melakukan `approve`/`revise`.
3. **Penguncian optimis masih opsional pada `revise_krs`:**
   - Field `version` pada `ReviseKRSRequest` bersifat `Optional[int] = None`; apabila klien tidak mengirim `version`, proteksi layar basi tidak aktif pada aksi revisi.
4. **Perbedaan semantik locking SQLite vs MySQL:**
   - SQLite mengabaikan `SELECT ... FOR UPDATE` dan hanya menerapkan *database-level write lock* (dengan retry terbatas + `version_id_col`). Pengujian konkurensi row-locking yang representatif wajib dijalankan terhadap MySQL InnoDB menggunakan `scripts/test_concurrent_krs_approval.py`.
5. **Notifikasi baru disimpan di database (`notifikasi`), belum dikirim ke kanal eksternal:**
   - Pengiriman email/WhatsApp/push notification sengaja tidak dijalankan di dalam transaksi database agar transaksi tidak menggantung pada I/O eksternal; diperlukan worker (*Transactional Outbox consumer*) pada iterasi berikutnya untuk mengirim notifikasi tersebut.
6. **Non-atomisitas DDL migrasi `20261220_0005` khusus SQLite:**
   - Untuk mencegah `DROP TABLE krs` oleh batch mode SQLite memicu `ON DELETE CASCADE` yang menghapus baris `krs_detail`, migrasi menonaktifkan sementara `PRAGMA foreign_keys` di luar transaksi aktif; bila gagal di tengah jalan di SQLite, diperlukan pengecekan manual (tidak memengaruhi MySQL yang menggunakan `ALTER TABLE` native).

## Checklist Review
- [ ] Tidak ada mutasi langsung `krs.status = ...` di luar `KRS.transition()` (ditegakkan via `@validates("status")` di model & tes AST)
- [ ] Lapisan service (`app/services/krs_*.py`) tetap 100% bebas dari impor FastAPI maupun `HTTPException`
- [ ] Router `app/routers/krs.py` tetap tipis (tanpa logika bisnis dan tanpa `try/except` manual)
- [ ] `logs/ai-usage-log.md` sudah diperbarui untuk seluruh prompt terkait
