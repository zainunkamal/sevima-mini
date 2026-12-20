## AI Usage Log: Minggu 1

### Prompt #1 (versi: V1)
- **Tanggal / alat AI:** 13 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Membuat rancangan awal (*draft*) class diagram UML sistem informasi akademik "SEVIMA Mini" sesuai komponen dan batasan spesifikasi awal.
- **Prompt:**
  ```text
  Anda adalah arsitek sistem dan pakar OOP senior.

  Konteks:
  Buat class diagram UML untuk sistem informasi akademik kampus kecil
  bernama "SEVIMA Mini" dengan modul PMB, KRS, jadwal, nilai, dan pembayaran SPP.

  Komponen:
  - User sebagai abstract base class (id, username, password, email;
    method login dan logout) dengan 4 turunan:
    Mahasiswa (NIM, program studi, semester), Dosen (NIDN),
    Admin, dan CalonMahasiswa (nomor pendaftaran, status seleksi).
  - Course: kode, nama, jumlah SKS, daftar prasyarat (relasi ke Course lain).
  - Enrollment: penghubung Mahasiswa dan Course; atribut semester,
    tahun akademik, status (draft, pending, disetujui).
  - Schedule: hari, jam mulai, jam selesai, ruangan.
  - Grade: nilai angka dan nilai huruf, terhubung ke Enrollment.
  - Payment: tagihan SPP per semester, jumlah, tanggal bayar,
    status (lunas, menunggak).

  Batasan:
  - Terapkan prinsip SOLID, terutama Single Responsibility
    (tidak ada kelas dengan lebih dari 10 method).
  - Gunakan composition untuk relasi kuat dan aggregation untuk relasi lemah.
  - Wajib tulis visibility modifier (+, -, #); password harus private.
  - Wajib tulis kardinalitas pada setiap relasi.
  - Relasi many-to-many harus dipecah dengan kelas perantara.
  - Aturan bisnis: maksimal 24 SKS per KRS, cegah pendaftaran ganda.
  - Jangan membuat kelas di luar komponen di atas.

  Format output:
  Hanya kode Mermaid classDiagram dalam satu code block,
  tanpa penjelasan panjang.
  ```
- **Output ringkas:** Kode Mermaid class diagram awal berisi 10 kelas lengkap dengan pemecahan relasi many-to-many melalui `Enrollment`, disimpan di [class-diagram.mmd](file:///home/zainun/git/istn/sevima-mini/diagram/class-diagram.mmd).
- **Masalah ditemukan:**
  1. Atribut pada kelas `User` (`id`, `username`, `email`) masih menggunakan visibility `protected (#)`.
  2. Belum ada accessor public (getter/setter) pada kelas `User`.
  3. Fungsionalitas penghitungan IPK (`hitungIPK()`) belum ada pada kelas `Mahasiswa`.
  4. Belum ada method accessor pada beberapa entitas turunan (`Admin`, `Enrollment`, `Payment`).
- **Revisi manual saya:** Meminta AI memperketat enkapsulasi dengan mengubah semua atribut menjadi `private (-)`, menyediakan method akses publik (`+`), dan menempatkan method `hitungIPK()` khusus pada kelas `Mahasiswa`.
- **Alasan revisi:** Menerapkan prinsip enkapsulasi OOP secara ketat (*information hiding*) dan memastikan tanggung jawab penghitungan IPK berada pada pemegang data nilai mahasiswa (*Information Expert*).
- **Commit terkait:** `58f6338` - `feat: initial commit with SEVIMA Mini UML class diagram` [AI-assisted]

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** AI mampu memetakan 10 kelas requirement dan memecah relasi M:N secara tepat dengan kardinalitas, namun visibilitas atribut `User` masih berstatus protected (`#`) dan fungsionalitas `hitungIPK()` belum terdefinisi.
- **Plan:** Menginstruksikan AI untuk memperketat enkapsulasi (semua atribut private), menambahkan getter/setter publik, dan menambahkan method `hitungIPK()` eksklusif di `Mahasiswa`.
- **Act:** Memberikan prompt perbaikan spesifikasi atribut/method dan meminta inisialisasi repositori Git beserta commit awal.
- **Reflect:** AI sangat efektif menyusun kerangka diagram secara cepat, namun instruksi enkapsulasi perlu dipertegas agar tidak menggunakan akses `protected` yang berlebihan.

---

### Prompt #2 (versi: V2)
- **Tanggal / alat AI:** 13 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Menyempurnakan visibilitas atribut menjadi private penuh, melengkapi method accessor publik, menambahkan method `hitungIPK()` pada `Mahasiswa`, serta menyusun dokumentasi spesifikasi OOP.
- **Prompt:**
  ```text
  Lengkapi atribut dan method setiap kelas dengan tipe data dan visibility (+, -, #). Aturan: atribut sebanyak mungkin private, akses lewat method public; hitungIPK() hanya di Mahasiswa (bukan di User); tidak ada kelas dengan lebih dari 10 method. Jangan menambah kelas baru. Output: kode Mermaid classDiagram lengkap dalam satu code block, lalu daftar singkat perubahan yang Anda buat.
  ```
- **Output ringkas:** Diagram Versi 2 dengan atribut private penuh, method `+hitungIPK() double` pada `Mahasiswa`, accessor publik lengkap, dan dokumentasi detail di [class-diagram.md](file:///home/zainun/git/istn/sevima-mini/diagram/class-diagram.md).
- **Masalah ditemukan:**
  1. Relasi `Course` ke `Enrollment`, `Dosen` ke `Course`, dan `Course` ke `Course (Prasyarat)` masih memakai notasi agregasi (`o--`), padahal secara semantik OOP bukan relasi kepemilikan wadah-bagian (*whole-part*).
  2. Kardinalitas `Course` ke `Schedule` tertulis `1..*`, padahal mata kuliah baru di katalog kurikulum belum tentu langsung memiliki jadwal penawaran semester.
- **Revisi manual saya:** Melakukan pengujian arsitektur relasi menggunakan uji wadah-bagian (*lifecycle dependency*) dan uji *is-a* pada tabel perbandingan sebelum mengubah diagram.
- **Alasan revisi:** Mencegah kekeliruan klasifikasi relasi antara Asosiasi, Agregasi, dan Komposisi agar representasi UML benar-benar presisi secara formal.
- **Commit terkait:** `f5d2df3` - `docs: enrich class diagram documentation with OOP specs and business rules` [AI-assisted]

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Enkapsulasi privat dan pembatasan $\le 10$ method per kelas telah terpenuhi dengan baik di Versi 2, namun semantik relasi agregasi masih rancu dengan asosiasi biasa.
- **Plan:** Menganalisis seluruh relasi dengan kriteria ketat: "Jika wadahnya dihapus, apakah bagiannya ikut hilang?" dan menyajikannya dalam tabel evaluasi.
- **Act:** Meminta AI meninjau relasi dan menyajikan hasil analisis tabel tanpa langsung mengubah diagram.
- **Reflect:** Pendekatan *review-first* via tabel analisis sangat membantu memvalidasi konsep sebelum mengubah kode/artefak desain.

---

### Prompt #3 (versi: V3)
- **Tanggal / alat AI:** 13 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Meninjau dan menentukan jenis relasi yang tepat (*association*, *aggregation*, *composition*, *inheritance*) melalui uji wadah-bagian (*lifecycle dependency*) dan uji *is-a*, yang kemudian diterapkan pada diagram Versi 3.
- **Prompt:**
  ```text
  Tinjau relasi pada class diagram tersebut:
  Untuk setiap relasi, tentukan jenis yang tepat (association, aggregation, composition, inheritance) dengan uji: "jika wadahnya dihapus, apakah bagiannya ikut hilang?". Periksa juga kardinalitas dan uji is-a pada setiap pewarisan. Sajikan dalam tabel: relasi | jenis sekarang | jenis seharusnya | alasan. Jangan mengubah diagram dulu.
  ```
- **Output ringkas:** Tabel analisis lengkap relasi yang mengevaluasi uji wadah dan uji *is-a*, dilanjutkan dengan penerapan refactoring relasi ke Versi 3 pada [class-diagram.mmd](file:///home/zainun/git/istn/sevima-mini/diagram/class-diagram.mmd) dan bukti visual [diagram_versi_3.png](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-01/diagram_versi_3.png).
- **Masalah ditemukan:**
  1. Relasi `Course - Enrollment`, `Dosen - Course`, dan `Course - Course (Prasyarat)` tidak memenuhi kriteria wadah-bagian (*whole-part*) sehingga salah diklasifikasikan sebagai agregasi (`o--`), seharusnya asosiasi referensial (`-->`).
  2. Kardinalitas minimum jadwal `Course` ke `Schedule` terlalu restriktif (`1..*`), seharusnya `0..*` agar mata kuliah kurikulum baru dapat dibuat sebelum jadwal disusun.
- **Revisi manual saya:** Menyetujui rekomendasi tabel analisis dan meminta AI menerapkan perubahan relasi tersebut ke diagram, membuat screenshot Versi 3, dan melakukan commit.
- **Alasan revisi:** Memastikan seluruh relasi diagram patuh pada semantik UML formal dan mencerminkan siklus hidup objek sesungguhnya.
- **Commit terkait:** `46604ef` - `feat: apply relational refactoring (version 3) and add screenshot evidence` [AI-assisted]

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Uji wadah membuktikan bahwa banyak relasi yang sebelumnya dianggap agregasi sebenarnya hanyalah asosiasi referensial biasa karena entitas target memiliki siklus hidup independen.
- **Plan:** Mengubah notasi agregasi (`o--`) menjadi asosiasi (`-->`) pada relasi non-wadah dan melonggarkan batas minimum kardinalitas jadwal.
- **Act:** Meminta AI mengimplementasikan hasil tabel analisis ke dalam file Mermaid, menghasilkan screenshot pembuktian, dan melakukan commit Versi 3.
- **Reflect:** Uji "jika wadah dihapus, apakah bagian ikut hilang?" adalah instrumen verifikasi yang sangat konkret untuk membedakan komposisi, agregasi, dan asosiasi secara objektif.

---

### Prompt #4 (versi: V4)
- **Tanggal / alat AI:** 13 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Mengidentifikasi dan membedah 5 kelemahan arsitektural terbesar pada sistem (fokus pada God Object, circular dependency, rigid inheritance, dll) sebagai landasan perbaikan Versi 4.
- **Prompt:**
  ```text
  Tinjau class diagram di atas. Sebutkan 5 kelemahan terbesar, diurutkan dari yang paling berisiko. Periksa khusus: God Object (kelas dengan terlalu banyak tanggung jawab), circular dependency, inheritance yang tidak lolos uji is-a, aggregation/composition tertukar, atribut yang seharusnya private tetapi public, kardinalitas yang salah, dan kelas yang tidak ada di requirement. Jangan memperbaiki dulu, hanya berikan kritik.
  ```
- **Output ringkas:** Laporan kritik arsitektur 5 kelemahan terbesar sistem yang diurutkan berdasarkan risiko, dilanjutkan dengan penyelesaian 4 kelemahan paling kritis ke dalam diagram Versi 4 pada [class-diagram.mmd](file:///home/zainun/git/istn/sevima-mini/diagram/class-diagram.mmd) dan bukti visual [diagram_versi_4.png](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-01/diagram_versi_4.png).
- **Masalah ditemukan:**
  1. Terputusnya relasi jadwal: `Schedule` tidak terhubung ke `Enrollment` dan `Dosen` (*broken operational workflow*).
  2. Anti-pattern *subclassing a lifecycle state* pada `CalonMahasiswa` vs `Mahasiswa` (tidak ada transisi peran saat diterima).
  3. Ketergantungan siklik (*circular dependency*) dua arah antara `Course` dan `Mahasiswa`.
  4. Ambiguitas peran `Enrollment` dan penumpukan tanggung jawab KRS semesteran pada kelas `Mahasiswa`.
- **Revisi manual saya:** Meminta AI memperbaiki 4 kelemahan kritis tersebut dengan: menghubungkan `Schedule` ke `Enrollment` dan `Dosen`, menambahkan method konversi peran PMB, memutus *circular dependency* dengan signature `String[]`, serta menata delegasi SKS.
- **Alasan revisi:** Menyelamatkan alur kerja fungsional operasional akademik (KRS & Jadwal) dan mengeliminasi kopling antarmodul agar sistem memenuhi standar arsitektur tingkat lanjut.
- **Commit terkait:** `a8fce29` - `feat: resolve architectural flaws 1-4 (version 4) and add screenshot evidence` [AI-assisted]

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Kritik arsitektur mengungkap bahwa meskipun diagram sudah rapi secara visual dan enkapsulasi, ada celah fatal pada alur data operasional (jadwal tidak terhubung ke KRS) dan kopling melingkar.
- **Plan:** Menyusun solusi arsitektural untuk 4 isu kritis tanpa menambah kelas di luar requirement 10 kelas awal.
- **Act:** Meminta AI mengaplikasikan solusi perbaikan 1–4, meregenerasi screenshot bukti visual Versi 4, dan melakukan commit final.
- **Reflect:** Siklus evaluasi kritis berbasis risiko (*risk-driven refinement*) menghasilkan rancangan arsitektur yang tidak hanya patuh pada sintaks OOP, tetapi juga kokoh secara logika domain operasional.

---

## AI Usage Log: Minggu 2

### Prompt #1 (versi: Use Case Diagram V1)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Merancang Use Case Diagram formal UML 2.5 untuk sistem informasi akademik "SEVIMA Mini" dengan batasan 4 aktor, 10 use case, serta penentuan relasi `<<include>>` dan `<<extend>>` yang tepat.
- **Prompt:**
  ```text
  Anda adalah analis sistem dan arsitek OOP senior.

  Konteks: sistem informasi akademik "SEVIMA Mini".

  Buat use case diagram dengan:
  - Aktor: Mahasiswa, Dosen (PA), Admin Akademik, Sistem PMB.
  - Use case: Daftar sebagai Calon Mahasiswa, Verifikasi Berkas, Isi KRS,
    Cek Prasyarat, Approve KRS, Ajukan Revisi KRS, Input Nilai,
    Generate Transkrip, Bayar SPP, Bayar Denda Keterlambatan.
  - Tandai <<include>> dan <<extend>> yang benar:
    include = langkah wajib (panah dari use case dasar ke yang di-include);
    extend = tambahan bersyarat (panah dari use case tambahan ke use case dasar).
  - Semua use case di dalam system boundary "SEVIMA Mini"; aktor di luar.
  - Nama use case: kata kerja + objek, dari sudut pandang pengguna.

  Format output: kode PlantUML dalam satu code block (Mermaid tidak punya
  tipe use case bawaan). Setelah itu, jelaskan singkat alasan setiap
  relasi include dan extend.
  ```
- **Output ringkas:** Kode PlantUML tersimpan di [use-case-diagram.puml](file:///home/zainun/git/istn/sevima-mini/diagram/use-case-diagram.puml), spesifikasi lengkap di [use-case-diagram.md](file:///home/zainun/git/istn/sevima-mini/diagram/use-case-diagram.md), dan bukti visual di [use_case_versi_1.png](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-02/use_case_versi_1.png).
- **Keputusan Arsitektur Utama:**
  1. `(Isi KRS) ..> (Cek Prasyarat) : <<include>>`: Langkah validasi wajib internal.
  2. `(Bayar Denda Keterlambatan) ..> (Bayar SPP) : <<extend>>`: Perluasan bersyarat jika melewati jatuh tempo.
  3. `(Ajukan Revisi KRS) ..> (Isi KRS) : <<extend>>`: Percabangan kondisional jika ditolak Dosen PA atau masa KPRS.
  4. Pemisahan domain pembayaran SPP dan pendaftaran PMB dari dependensi sinkron use case.
- **Commit terkait:** `28d7e3f` - `feat: add use case diagram (version 1) and screenshot evidence` [AI-assisted]

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Standar UML 2.5 membedakan secara tegas langkah wajib (`<<include>>`) yang selalu dieksekusi dari use case dasar, dengan cabang alternatif/bersyarat (`<<extend>>`) yang mengarah balik ke use case dasar saat kondisi tertentu terpenuhi.
- **Plan:** Menyusun arsitektur use case dengan memisahkan boundary sistem, memetakan aktor manusia vs sistem eksternal, dan menerapkan relasi include/extend secara presisi tanpa anti-pattern.
- **Act:** Meng-generate kode PlantUML, merender artefak gambar PNG, menyimpannya ke `diagram/` dan `perbaikan/minggu-02/`, serta memperbarui dokumentasi proyek.
- **Reflect:** Kejelasan batasan tanggung jawab aktor (*boundaries of concern*) dan pemisahan prakondisi waktu (*temporal separation*) sangat penting agar Use Case Diagram mencerminkan interaksi pengguna nyata dan bukan sekadar diagram alir proses (flowchart).

---

### Prompt #2 (versi: Sequence Diagram Validasi KRS V1)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Merancang Sequence Diagram UML interaksi objek untuk skenario Validasi KRS dengan 6 partisipan, penerapan fragmen `loop`, `opt`, `alt`, serta pola *error accumulator* untuk menampung seluruh pesan kesalahan sekaligus.
- **Prompt:**
  ```text
  Anda adalah arsitek OOP senior.

  Buat sequence diagram validasi KRS dengan partisipan yang SAMA dengan
  class diagram saya: [DAFTAR NAMA KELAS, mis. Mahasiswa, KRSManager,
  KRSValidator, Repository, NotificationService, DosenPA].

  Alur:
  1. Mahasiswa submit KRS ke KRSManager.
  2. KRSManager mendelegasikan validasi ke KRSValidator.
  3. KRSValidator memakai fragmen loop untuk cek prasyarat setiap mata
     kuliah lewat Repository.
  4. KRSValidator (self call) menghitung total SKS, batas maksimal 24.
  5. KRSValidator cek jadwal bentrok.
  6. Jika valid: simpan KRS status "pending approval", kirim notifikasi
     ASINKRON ke DosenPA melalui NotificationService.

  Alternate flow (fragmen alt; kumpulkan SEMUA error sekaligus):
  - Prasyarat belum lulus: pesan menyebut mata kuliah prasyarat yang kurang.
  - Total SKS > 24: pesan menyebut total dan batas (mis. "SKS Anda 26, batas 24").
  - Jadwal bentrok: pesan menyebut dua mata kuliah yang bertabrakan.

  Format output: Mermaid sequenceDiagram dalam satu code block,
  tanpa penjelasan panjang.
  ```
- **Output ringkas:** Kode sumber Mermaid tersimpan di [sequence-diagram.mmd](file:///home/zainun/git/istn/sevima-mini/diagram/sequence-diagram.mmd), spesifikasi teknis di [sequence-diagram.md](file:///home/zainun/git/istn/sevima-mini/diagram/sequence-diagram.md), dan bukti visual tangkapan layar di [sequence_diagram_versi_1.png](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-02/sequence_diagram_versi_1.png).
- **Keputusan Arsitektur Utama:**
  1. Penerapan pola *Error Accumulator* pada `KRSValidator` agar validasi tidak berhenti prematur (*fail-fast*) melainkan mengevaluasi seluruh aturan (prasyarat, batas 24 SKS, dan jadwal bentrok) untuk memberikan umpan balik menyeluruh kepada mahasiswa.
  2. Penggunaan pesan asinkron (`-)`) dari `KRSManager` ke `NotificationService` untuk mencegah latensi pengiriman pesan menghambat alur respon pengajuan KRS.
- **Commit terkait:** `910b8f0` - `feat: add KRS validation sequence diagram (version 1) and screenshot evidence` [AI-assisted]

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Dalam skenario validasi formulir kompleks seperti KRS, mahasiswa membutuhkan umpan balik komprehensif atas semua kesalahan yang terjadi sekaligus daripada harus memperbaiki satu per satu secara berulang.
- **Plan:** Memetakan interaksi 6 kelas/komponen secara modular dengan pembagian peran SRP (Manager sebagai orkestrator, Validator sebagai domain rule engine, Repository sebagai data access, NotificationService sebagai pemroses event asinkron).
- **Act:** Menulis diagram interaksi Mermaid yang patuh kaidah aktivasi objek dan fragmen kontrol, merender hasil grafis ke direktori perbaikan Minggu 2, serta memperbarui dokumentasi.
- **Reflect:** Sequence diagram memperjelas batasan temporal dan pesan inter-objek yang tidak terlihat pada class diagram statis, melengkapi arsitektur SEVIMA Mini menjadi siap diimplementasikan ke kode sumber.

---

### Prompt #3 (versi: Sequence Diagram PMB V1)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Merancang Sequence Diagram UML untuk alur Penerimaan Mahasiswa Baru (PMB) dengan 6 partisipan, penerapan Factory Pattern (`UserFactory`), pemanggilan notifikasi asinkron, serta penanganan *alternate flow* berkas tidak lengkap dan ketahanan kegagalan pengiriman email (*retry/log*).
- **Prompt:**
  ```text
  Buat sequence diagram pendaftaran mahasiswa baru (PMB) dengan partisipan:
  CalonMahasiswa, PMBService, Database, Admin, UserFactory,
  NotificationService.

  Alur: daftar -> PMBService simpan ke Database -> kembalikan nomor
  pendaftaran; Admin verifikasi berkas dan nyatakan lulus; PMBService
  meminta UserFactory membuat Mahasiswa lengkap dengan NIM; simpan; kirim
  pesan ASINKRON ke NotificationService; email berisi NIM dan akun.

  Tambahkan alternate flow (fragmen alt): berkas tidak lengkap, dan email
  gagal terkirim (retry/log, jangan membatalkan pendaftaran).

  Format: Mermaid sequenceDiagram dalam satu code block.
  ```
- **Output ringkas:** Kode sumber Mermaid tersimpan di [pmb-sequence-diagram.mmd](file:///home/zainun/git/istn/sevima-mini/diagram/pmb-sequence-diagram.mmd), spesifikasi teknis di [pmb-sequence-diagram.md](file:///home/zainun/git/istn/sevima-mini/diagram/pmb-sequence-diagram.md), dan bukti visual tangkapan layar di [pmb_sequence_diagram_versi_1.png](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-02/pmb_sequence_diagram_versi_1.png).
- **Keputusan Arsitektur Utama:**
  1. Penggunaan pola kreasi `UserFactory` untuk enkapsulasi instansiasi objek `Mahasiswa`, format kalkulasi NIM, dan kredensial akun pengguna baru.
  2. Isolasi kegagalan notifikasi email: jika pengiriman email gagal setelah 3 kali retry, error dicatat ke `Database` tanpa melakukan *rollback* terhadap status kelulusan mahasiswa baru (*non-blocking resilient notification*).
  3. Penanganan verifikasi berkas tidak lengkap dengan notifikasi revisi ke `CalonMahasiswa`.
- **Commit terkait:** `0126f14` - `feat: add PMB sequence diagram (version 1) and screenshot evidence` [AI-assisted]

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Pada alur pendaftaran mahasiswa baru, proses administratif (pemberian NIM & akun) memiliki dependensi transaksi yang kritis, sementara pengiriman notifikasi email bersifat *eventual consistency*.
- **Plan:** Memisahkan alur transaksi utama dengan komunikasi asinkron (`-)`), menambahkan mekanisme retry dan logging (DLQ pattern) agar kegagalan layanan email pihak ketiga tidak membatalkan proses penerimaan mahasiswa.
- **Act:** Mengimplementasikan diagram interaksi Mermaid dengan fragmen `alt` bertingkat, mengonversi ke artefak visual beresolusi tinggi, dan menyimpannya ke direktori repositori.
- **Reflect:** Pemodelan alternate flow yang tangguh (*resilient architecture*) membedakan rancangan sistem level pemula dengan arsitektur enterprise siap produksi.

---

### Prompt #4 (versi: Penyelarasan Penuh Arsitektur & Sinkronisasi Opsi A)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Menyelaraskan seluruh ketidaksinkronan antara Class Diagram, Use Case Diagram, dan Sequence Diagrams menggunakan Opsi A (Layered Architecture), serta melengkapi sequence diagram hingga mencakup 100% use case.
- **Prompt:**
  ```text
  oke saya mau kamu sesuaikan semuanya berdasarkan temuan sinkronisasi diatas. Untuk No.1 saya ingin menggunakan Opsi A
  ```
- **Output ringkas:**
  1. Class Diagram diperbarui ke Versi 5 dengan penambahan `KRSManager`, `KRSValidator`, `PMBService`, `UserFactory`, `Repository`, dan `NotificationService`.
  2. Use Case Diagram diselaraskan dengan penambahan aktor `Calon Mahasiswa` mendampingi `Sistem PMB`.
  3. Sequence Diagram KRS dan PMB diselaraskan method dan partisipannya (`Dosen` dan `Repository`).
  4. Penambahan 3 Sequence Diagram baru: `krs-approval-sequence-diagram.mmd` (Approve/Revisi KRS), `payment-sequence-diagram.mmd` (Bayar SPP & Denda), dan `grading-transcript-sequence-diagram.mmd` (Input Nilai & Transkrip) sehingga 100% dari 10 use case terpetakan.
  5. Seluruh bukti visual tangkapan layar dirender dan disimpan di folder `perbaikan/minggu-02/`.
- **Keputusan Arsitektur Utama:**
  - Menerapkan arsitektur berlapis (Clean/Layered Architecture) yang memisahkan Controller/Manager, Domain Service, Factory, Data Access (Repository), dan Infrastructure (Notification).
  - Konsistensi 100% antara signature method di Class Diagram dan pemanggilan pesan di seluruh Sequence Diagram.
- **Commit terkait:** `177e78b` - `feat: synchronize class diagram (v5), use case (v2), and complete 100% sequence coverage` [AI-assisted]

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Hasil audit komparasi silang (*cross-model verification*) mengungkap ketimpangan antara model data statis (hanya entitas) dengan model dinamis (yang membutuhkan lapisan service dan repository).
- **Plan:** Mengadopsi Opsi A secara terstruktur dengan mengekspansi Class Diagram ke Versi 5, menyelaraskan nama aktor dan method, serta menutup celah use case yang belum memiliki sequence diagram.
- **Act:** Memperbarui kode Mermaid dan PlantUML, merender 7 diagram beresolusi tinggi, dan menyinkronkan seluruh dokumentasi teknis proyek.
- **Reflect:** Model sistem perangkat lunak yang matang harus memiliki koherensi vertikal (antar-lapisan arsitektur) dan horizontal (antar-sudut pandang UML: struktural, fungsional, dan perilaku interaksi).

---

### Prompt #5 (versi: Refactor Arsitektur SOLID Penuh - Versi 6)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Melakukan audit kritis dan refactoring class diagram SEVIMA Mini terhadap prinsip SOLID, mengeliminasi God Object `Admin`, memecah layanan spesifik per modul, mengimplementasikan antarmuka peran (*role-based interfaces*), serta menerapkan *Strategy Pattern* (`ValidationRule`) dan abstraksi kanal notifikasi (`NotificationChannel`) berbasis *Dependency Injection*.
- **Prompt:**
  ```text
  Audit class diagram berikut terhadap prinsip SOLID, fokus pada
  Single Responsibility dan Dependency Inversion:

  Identifikasi kelas yang punya terlalu banyak tanggung jawab (God Object).
  Usulkan pemecahan menjadi service per modul: PMBService, KRSService +
  KRSValidator, JadwalService, NilaiService, KeuanganService, PresensiService, NotificationService. Gunakan interface kecil sesuai peran (mis. PengisiKRS, PenyetujuKRS, Penilai), NotificationChannel, dan
  ValidationRule, dengan dependency injection.
  Output: 
  (1) tabel temuan: kelas | pelanggaran | prinsip SOLID,
  (2) class diagram hasil refactor dalam Mermaid, 
  (3) alasan singkat tiap perubahan.
  ```
- **Output ringkas:** Kode sumber Mermaid Versi 6 tersimpan di [class-diagram.mmd](file:///home/zainun/git/istn/sevima-mini/diagram/class-diagram.mmd), dokumentasi teknis di [class-diagram.md](file:///home/zainun/git/istn/sevima-mini/diagram/class-diagram.md), dan bukti visual tangkapan layar di [class_diagram_versi_6.png](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-02/class_diagram_versi_6.png).
- **Keputusan Arsitektur Utama:**
  1. Pemecahan God Object `Admin` & `Mahasiswa`: Logika operasional didelegasikan ke 7 service spesifik modul (`PMBService`, `KRSService`, `JadwalService`, `NilaiService`, `KeuanganService`, `PresensiService`, `NotificationService`).
  2. Penerapan *Interface Segregation Principle* (ISP) & *Dependency Inversion Principle* (DIP) melalui antarmuka peran: `PengisiKRS`, `PenyetujuKRS`, `Penilai`.
  3. Pemisahan aturan validasi dengan *Strategy Pattern* (`ValidationRule`) dan abstraksi komunikasi (`NotificationChannel`).
  4. Entitas domain bersih (*Clean POCO / High Cohesion*) bebas dari logika komputasi operasional.
- **Commit terkait:** `fefffa3` - `feat: refactor class diagram to version 6 adhering to full SOLID principles` [AI-assisted]

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Meskipun sistem sudah memiliki lapisan service, kelas `Admin` dan entitas `Mahasiswa` masih menanggung beban tanggung jawab berlebih (God Object & bloated entities), sementara validasi dan notifikasi belum terabstraksi dengan Dependency Inversion.
- **Plan:** Memecah tanggung jawab ke service modular berbasis modul akademik, mendefinisikan antarmuka peran ramping, serta menerapkan pola Strategy dan Inversion of Control.
- **Act:** Mengimplementasikan Class Diagram Versi 6 dalam Mermaid, merender screenshot beresolusi tinggi (700 KB), memperbarui spesifikasi teknis dan dokumentasi perbaikan.
- **Reflect:** Penerapan prinsip SOLID secara ketat mengubah arsitektur monolitik prosedural menjadi sistem berorientasi objek yang fleksibel (*extensible*), mudah diuji (*testable*), dan siap diadopsi dalam skala produksi.

---

### Prompt #6 (versi: V7 - Integrasi Design Patterns: Factory, Observer, Strategy)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Mengintegrasikan tiga pola desain (*GoF Design Patterns*) secukupnya tanpa menambah kelas yang tidak perlu: Factory Pattern (`UserFactory` dengan invarian mutlak mahasiswa wajib ber-NIM), Observer Pattern (`KRSSubscriber` & `KRSManager`), dan Strategy Pattern (`ValidationRule` beserta 3 aturan konkret yang diagregasi oleh `KRSValidator`).
- **Prompt:**
  ```text
  Pada class diagram saya.

  Tambahkan tiga pattern secukupnya, tanpa menambah kelas yang tidak perlu:
  1. Factory: UserFactory yang membuat Mahasiswa, Dosen, Admin, dan
     CalonMahasiswa (Mahasiswa selalu punya NIM).
  2. Observer: KRSManager mengumumkan event perubahan status KRS;
     Mahasiswa, Dosen PA, dan bagian akademik adalah subscriber.
  3. Strategy: interface ValidationRule dengan implementasi
     CekPrasyaratRule, CekBatasSKSRule, CekJadwalBentrokRule, sehingga
     aturan baru (mis. CekTunggakanRule) bisa ditambah tanpa mengubah
     KRSValidator (Open/Closed).

  Output: Mermaid classDiagram yang diperbarui + penjelasan singkat
  manfaat tiap pattern di sistem ini.
  ```
- **Output ringkas:** Kode sumber Mermaid Versi 7 pada [class-diagram.mmd](file:///home/zainun/git/istn/sevima-mini/diagram/class-diagram.mmd), dokumentasi teknis lengkap di [class-diagram.md](file:///home/zainun/git/istn/sevima-mini/diagram/class-diagram.md), dokumentasi evolusi di [perbaikan/README.md](file:///home/zainun/git/istn/sevima-mini/perbaikan/README.md), sinkronisasi [README.md](file:///home/zainun/git/istn/sevima-mini/README.md), serta artefak visual [class_diagram_versi_7.png](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-02/class_diagram_versi_7.png) dan [class_diagram_design_patterns.png](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-02/class_diagram_design_patterns.png).
- **Keputusan Arsitektur Utama:**
  1. **Factory Pattern (`UserFactory`):** Memusatkan instansiasi turunan `User`. Mengunci invarian bisnis bahwa `createMahasiswa(...)` wajib menerima parameter `nim`, sehingga mustahil menciptakan objek `Mahasiswa` berstatus *invalid* (tanpa NIM) di dalam memori sistem.
  2. **Observer Pattern (`KRSSubscriber` & `KRSManager`):** `KRSManager` mempublikasikan event `onStatusKRSChanged` kepada seluruh observer (`Mahasiswa`, `Dosen`, `Admin`) yang mengimplementasikan `KRSSubscriber`. Mengeliminasi *tight coupling* antara alur persetujuan KRS dan subsistem notifikasi pihak berkepentingan.
  3. **Strategy Pattern (`ValidationRule` & `KRSValidator`):** `KRSValidator` bertindak sebagai *Rule Engine* independen yang mengeksekusi daftar `ValidationRule` (`CekPrasyaratRule`, `CekBatasSKSRule`, `CekJadwalBentrokRule`). Penambahan aturan bisnis baru (misal `CekTunggakanRule`) dapat dilakukan secara *plug-and-play* tanpa memodifikasi kode inti `KRSValidator` (*Open/Closed Principle*).
- **Commit terkait:** `02a4050` - `feat: integrate Factory, Observer, and Strategy design patterns into class diagram (version 7)` [AI-assisted]

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Meskipun sistem sudah menerapkan modularitas SOLID, proses kreasi user rawan inkonsistensi status (mahasiswa tanpa NIM), notifikasi perubahan status KRS berpotensi menimbulkan kopling langsung, dan penambahan aturan validasi KRS berisiko memodifikasi validator yang sudah stabil.
- **Plan:** Menyelaraskan arsitektur dengan 3 GoF pattern secara proporsional (*lean*): Factory untuk integritas data user, Observer untuk *loose-coupling* event KRS, dan Strategy untuk ekstensibilitas aturan validasi tanpa kelas berlebih.
- **Act:** Mengintegrasikan struktur kelas ke Mermaid, memperbarui dokumentasi teknis, menghasilkan rendering gambar resolusi tinggi melalui Kroki, serta mencatat riwayat pembaruan ke README dan log AI.
- **Reflect:** Desain pola (*design patterns*) yang diterapkan secara tepat sasaran mampu meningkatkan fleksibilitas dan ketahanan sistem tanpa menciptakan *over-engineering* atau kompleksitas yang tidak perlu.

---

## AI Usage Log: Minggu 3

### Prompt #1 (versi: V1 - Implementasi Model Data SQLAlchemy 2.0 & Migrasi Alembic PMB)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Mengimplementasikan model basis data modern SQLAlchemy 2.0 (`Mapped` dan `mapped_column`) dan skrip migrasi terkelola Alembic untuk 3 tabel modul PMB (`program_studi`, `jalur_masuk`, `calon_mahasiswa`) berbasis SQLite, menjamin integritas relasional via `PRAGMA foreign_keys = ON;`, dan memetakan batas penegakan constraint antara database dan aplikasi.
- **Prompt:**
  ```text
  Anda adalah backend engineer Python senior.

  Konteks: modul PMB (penerimaan mahasiswa baru) sistem akademik "SEVIMA Mini".
  Stack: Python, SQLAlchemy 2 (gaya Mapped dan mapped_column, BUKAN gaya lama
  declarative_base/Column), Alembic, database SQLite.

  Buat model SQLAlchemy dan migrasi Alembic untuk 3 tabel:
  1. program_studi: id (PK), kode (string 3 karakter, UNIQUE), nama, fakultas.
  2. jalur_masuk: id (PK), nama (UNIQUE; contoh SNBP, SNBT, Mandiri).
  3. calon_mahasiswa: id (PK), nama_lengkap (NOT NULL), email (UNIQUE, index,
     NOT NULL), phone (STRING, bukan integer), tanggal_lahir, alamat,
     program_studi_id (FK, NOT NULL), jalur_masuk_id (FK), status
     (ENUM: pending/approved/rejected, default pending, dengan CHECK constraint
     aktif), nim (nullable, UNIQUE), created_at (server_default now),
     approved_at (nullable).

  Syarat:
  - Migrasi punya fungsi upgrade DAN downgrade (downgrade menghapus
    calon_mahasiswa lebih dulu).
  - Aktifkan PRAGMA foreign_keys untuk SQLite.
  - Format nomor HP TIDAK divalidasi di database (SQLite tanpa regex bawaan);
    database cukup membatasi panjang.
  - Jelaskan singkat di mana setiap constraint ditegakkan (database atau aplikasi).

  Format output: kode per file (models, migrasi), lalu penjelasan singkat.
  ```
- **Output ringkas:**
  1. Modul engine dan koneksi basis data di `app/database.py` dengan hook listener `@event.listens_for(Engine, "connect")` untuk mengaktifkan `PRAGMA foreign_keys=ON;` secara otomatis pada setiap sesi koneksi SQLite.
  2. Model deklaratif ORM modern di `app/models/pmb.py` menggunakan `Mapped` dan `mapped_column` dengan relasi dua arah (`relationship`), pembatasan panjang kolom, dan `CheckConstraint` aktif untuk status PMB.
  3. Konfigurasi runner migrasi di `alembic/env.py` dengan penegakan SQLite pragma dan `render_as_batch=True`.
  4. Skrip migrasi terkelola di `alembic/versions/20261114_0001_create_pmb_tables.py` dengan implementasi `upgrade()` dan `downgrade()` terurut (tabel `calon_mahasiswa` dihapus lebih dulu untuk menjaga kepatuhan FK constraint).
  5. Dokumentasi dan matriks perbandingan tanggung jawab constraint antara basis data dan lapisan aplikasi di `perbaikan/minggu-03/README.md`.
- **Keputusan Arsitektur Utama:**
  1. **Aktivasi Pragma Foreign Keys SQLite:** SQLite menonaktifkan FK secara *default*. Penegakan dilakukan pada dua titik kritis: *runtime application connection* (`app/database.py`) dan *migration connection runner* (`alembic/env.py` & skrip migrasi).
  2. **Penyimpanan Nomor Telepon:** Nomor HP disimpan sebagai `VARCHAR(20)` (String, bukan Integer) untuk mempertahankan digit nol di awal (*leading zero*) dan kode negara (`+62`). Pembatasan panjang diterapkan di database, sedangkan validasi pola format diserahkan ke *application layer* (Pydantic / service layer) karena SQLite standar tidak memiliki mesin regex *native*.
  3. **Urutan Downgrade Konsisten:** Skrip migrasi `downgrade()` menghapus tabel `calon_mahasiswa` terlebih dahulu sebelum menghapus `jalur_masuk` dan `program_studi` guna mencegah pelanggaran integritas referensial.
- **Commit terkait:** `e990cec` - `feat(pmb): implement SQLAlchemy 2 models and Alembic migration for PMB module [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** SQLite memiliki karakteristik khusus di mana penegakan *foreign key* harus diaktifkan secara eksplisit per koneksi dan ketiadaan fungsi bawaan regex untuk validasi format teks kompleks.
- **Plan:** Menyusun konfigurasi SQLAlchemy 2.0 murni (`DeclarativeBase`, `Mapped`, `mapped_column`), menambahkan event listener koneksi engine SQLite, mengonfigurasi batch mode pada Alembic, dan merancang skema yang membagi peran validasi secara seimbang antara database dan domain aplikasi.
- **Act:** Mengimplementasikan kode per berkas secara modular (`app/database.py`, `app/models/pmb.py`, `alembic.ini`, `alembic/env.py`, skrip migrasi), mendokumentasikan spesifikasi di README Minggu 3, dan menyinkronkan struktur proyek.
- **Reflect:** Menegakkan aturan integritas pada level yang tepat (skema fisik di database, aturan format & siklus hidup bisnis di aplikasi) menghasilkan sistem yang tangguh, mencegah korupsi data, sekaligus menjaga efisiensi komputasi basis data.

---

### Prompt #2 (versi: V2 - Implementasi Endpoint Pendaftaran PMB FastAPI & Layered Architecture)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Membangun endpoint `POST /api/pmb/register` menggunakan FastAPI berbasis *Layered Architecture* (Router, Service, Schema/DTO, Model), menerapkan pencegahan *race condition* konkurensi email ganda, mengamankan privasi data pendaftar, dan merestrukturisasi penanganan error validasi menjadi HTTP 400 ramah pengguna.
- **Prompt:**
  ```text
  Anda adalah backend engineer Python senior.

  Konteks: berikut model SQLAlchemy dan struktur folder project saya
  (app/models, app/schemas, app/services, app/routers, app/database.py):
  [TEMPEL KODE MODEL + STRUKTUR FOLDER]

  Buat endpoint POST /api/pmb/register dengan FastAPI:
  - Skema Pydantic RegisterRequest: nama_lengkap minimal 3 karakter, email
    (EmailStr), phone (regex nomor HP Indonesia: awalan 08, 62, atau +62),
    tanggal_lahir, alamat, program_studi_id dan jalur_masuk_id lebih dari 0.
  - Skema respons PendaftarOut (jangan bocorkan alamat dan tanggal lahir).
  - Service: cek email ganda, cek program studi dan jalur masuk ada, simpan
    dengan status pending, tangani IntegrityError (race condition email).
  - Router tipis dengan dependency injection get_db (yield + finally).
  - Status code: 201 sukses, 409 email ganda, 400 referensi tidak valid,
    error validasi format -> 400 (ubah handler RequestValidationError).
  - Pesan error ramah; jangan kirim stack trace atau pesan DB mentah.

  Format output: kode per file, tanpa penjelasan panjang.
  ```
- **Output ringkas:**
  1. Generator dependency injection `get_db` pada [app/database.py](file:///home/zainun/git/istn/sevima-mini/app/database.py) dengan *lifecycle yield-finally* penutupan koneksi sesi.
  2. DTO validasi Pydantic v2 di [app/schemas/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/schemas/pmb.py) mencakup `RegisterRequest` (regex nomor HP `^(\+62|62|08)[0-9]{7,13}$`, panjang string, validasi email, `gt=0`) serta `PendaftarOut` yang menyaring atribut privat (`alamat` dan `tanggal_lahir`).
  3. Lapisan *domain service* di [app/services/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/services/pmb.py) dengan verifikasi eksistensi referensi foreign key serta blok pencegat *race condition* `try-except IntegrityError` (HTTP 409).
  4. Pengendali tipis (*thin router*) di [app/routers/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/routers/pmb.py) mendeklarasikan rute `POST /api/pmb/register` dengan respons `status_code=201`.
  5. Pengendali exception terpusat di [app/main.py](file:///home/zainun/git/istn/sevima-mini/app/main.py) yang menimpa `RequestValidationError` bawaan FastAPI menjadi respons HTTP 400 Bad Request dengan pesan humanis terstruktur.
  6. Suite pengujian endpoint otomatis di [tests/test_api_pmb.py](file:///home/zainun/git/istn/sevima-mini/tests/test_api_pmb.py) mencakup seluruh skenario validasi, status code, dan penyaringan privasi data.
  7. Pembaruan dokumentasi perbaikan Minggu 3 pada [perbaikan/minggu-03/README.md](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-03/README.md).
- **Keputusan Arsitektur Utama:**
  1. **Separation of Concerns (SoC):** Router hanya mengelola rute HTTP dan dependency injection, service memegang seluruh aturan transaksi dan orkestrasi integritas data, sedangkan schema mengelola serialisasi/deserialisasi.
  2. **Mitigasi Race Condition Konkurensi:** Pengecekan `db.query().filter().first()` rentan terhadap *time-of-check to time-of-use* (TOCTOU). Penambahan penanganan `IntegrityError` saat `db.commit()` menjamin keunikan email tetap aman pada level basis data.
  3. **Privacy by Design:** `PendaftarOut` tidak mengekspos atribut identitas sensitif seperti alamat tinggal dan tanggal lahir pendaftar ke publik.
  4. **Standarisasi Kontrak Error Client:** Menyelaraskan error validasi Pydantic ke standar HTTP 400 (bukan 422 default) agar seragam dengan penolakan referensi data tidak valid.
- **Commit terkait:** `32e97dd` - `docs: document PMB register endpoint implementation in perbaikan and update AI usage log [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Validasi input tidak boleh hanya mengandalkan lapisan web framework karena rawan *race condition* saat concurrent request dan rawan membocorkan *stack trace* internal basis data saat terjadi error SQL. Selain itu, FastAPI secara default menggunakan HTTP 422 untuk schema validation yang kerap tidak selaras dengan konvensi API standar (HTTP 400).
- **Plan:** Memisahkan tanggung jawab secara tegas menggunakan arsitektur berlapis, merancang DTO protektif (tanpa atribut sensitif), mengimplementasikan proteksi ganda (query check + exception interceptor), serta menimpa exception handler bawaan FastAPI.
- **Act:** Mengimplementasikan kode per berkas (`schemas/pmb.py`, `services/pmb.py`, `routers/pmb.py`, `main.py`), menambahkan automated tests dengan `TestClient`, serta mendokumentasikan matriks status code pada folder perbaikan.
- **Reflect:** Kombinasi validasi deklaratif Pydantic di pintu masuk API, verifikasi referensial di lapisan service, dan constraint unik di level basis data membentuk pertahanan berlapis (*defense in depth*) yang kokoh, aman, dan berorientasi pada pengalaman pengguna yang baik (*clean DX/UX*).

---

### Prompt #3 (versi: V3 - Prosedur Pengujian Swagger UI OpenAPI & Seeder Data Awal)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Menyediakan skrip pengisian data awal (*seeding*), panduan eksekusi server Uvicorn, dan prosedur pengujian interaktif antarmuka Swagger UI OpenAPI untuk modul PMB.
- **Prompt:**
  ```text
  cara testnya gmn agar saya bisa check via swagger
  ```
- **Output ringkas:**
  1. Skrip *seeder* otomatis di [app/seed.py](file:///home/zainun/git/istn/sevima-mini/app/seed.py) yang memuat data awal Program Studi (TIF, SIF, ARS, TEK) dan Jalur Masuk (SNBP, SNBT, Mandiri) untuk mencegah *foreign key error* saat pengujian manual.
  2. Panduan menjalankan server pengembangan Uvicorn menggunakan *virtual environment* lokal: `uvicorn app.main:app --reload --port 8000`.
  3. Prosedur pengujian interaktif melalui antarmuka Swagger UI di `http://127.0.0.1:8000/docs` lengkap dengan skenario uji payload valid (HTTP 201), validasi regex & panjang string (HTTP 400), serta email duplikat (HTTP 409).
- **Keputusan Arsitektur Utama:**
  - Swagger UI terintegrasi langsung melalui OpenAPI spec bawaan FastAPI (`/openapi.json`), mendokumentasikan skema input `RegisterRequest` dan skema output `PendaftarOut` secara otomatis dari model Pydantic.
  - Skrip *seeder* mandiri memastikan lingkungan lokal siap pakai tanpa perlu input data SQL manual.
- **Commit terkait:** `31d7f7f` - `feat(docs): add seed script, Swagger UI testing guide, and update AI usage log [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Pengujian endpoint yang memiliki ketergantungan relasi *foreign key* (seperti `program_studi_id` dan `jalur_masuk_id`) membutuhkan data referensi valid pada basis data agar tidak menghasilkan error validasi bisnis saat diuji melalui UI Swagger.
- **Plan:** Menyediakan skrip *seeder* idempotens yang mengisi data awal Program Studi dan Jalur Masuk jika belum tersedia, serta menyusun panduan langkah demi langkah menjalankan Uvicorn dan menguji skenario positif/negatif pada Swagger UI.
- **Act:** Mengimplementasikan berkas `app/seed.py`, mengeksekusi seeding ke database `sevima_mini.db`, memverifikasi endpoint `/docs` menghasilkan respons HTTP 200, dan mencatat dokumentasi ke dalam log AI.
- **Reflect:** Menyertakan instrumen data awal (*seed data*) dan dokumentasi Swagger yang interaktif sangat menyederhanakan siklus pengujian (*Developer Experience*) bagi pengembang maupun tim penguji QA.

---

### Prompt #4 (versi: V4 - Penguatan Keamanan, Eliminasi Error Masking, & Refactoring Murni SQLAlchemy 2.0)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Mengimplementasikan perbaikan kritis berdasarkan hasil audit arsitektur: mengeliminasi *blind exception handling* pada `IntegrityError`, mengadopsi sintaks murni SQLAlchemy 2.0 (`select`/`scalar`), memperketat regex nomor ponsel Indonesia, menambahkan validasi batas usia calon mahasiswa, serta memperbarui suite pengujian otomatis.
- **Prompt:**
  ```text
  sekarang saya mau kamu impementasikan kemudian saya mau kamu save ke AI-Usage-log dan dengan commit AI-Assited, terus saya mau kamu kasih tau cara untuk testingnya (ini hanya sebatas cari tau saja tanpa edit kode)
  ```
- **Output ringkas:**
  1. Pembaruan [app/services/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/services/pmb.py): Bermigrasi dari `db.query()` ke `db.scalar(select(...))` murni SQLAlchemy 2.0, serta mendiferensiasi pesan `IntegrityError` berdasarkan `exc.orig` (membedakan pelanggaran unique email, foreign key, atau check constraint).
  2. Pembaruan [app/schemas/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/schemas/pmb.py): Mengetatkan pola regex nomor HP seluler Indonesia `^(?:\+628|628|08)[1-9][0-9]{6,11}$`, menambahkan `@field_validator` usia `tanggal_lahir` (14–80 tahun), dan mengikat tipe respons `status` ke `StatusPMB`.
  3. Pembersihan prefix Pydantic pada pesan humanis di [app/main.py](file:///home/zainun/git/istn/sevima-mini/app/main.py).
  4. Penambahan skenario uji pada [tests/test_api_pmb.py](file:///home/zainun/git/istn/sevima-mini/tests/test_api_pmb.py) untuk tanggal lahir masa depan dan validasi nomor HP non-seluler (14 unit test lolos 100%).
  5. Pembaruan dokumentasi perbaikan di [perbaikan/minggu-03/README.md](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-03/README.md).
- **Keputusan Arsitektur Utama:**
  1. **Eliminasi Error Masking:** Menghilangkan asumsi salah bahwa setiap `IntegrityError` pasti berasal dari email ganda. Pengecekan spesifik pada string origin driver basis data memastikan pelanggaran foreign key atau check constraint tetap dikembalikan dengan kode dan konteks yang tepat.
  2. **Konsistensi Modern Python Stack:** Seluruh query di service layer kini patuh pada standar SQLAlchemy 2.0 (`select` statement).
  3. **Penyempurnaan Validasi Domain:** Mencegah anomali tanggal lahir di masa depan atau usia di luar rentang perkuliahan wajar secara deklaratif di lapisan Pydantic DTO.
- **Commit terkait:** `641baca` - `feat(api): implement security hardening and SQLAlchemy 2 query refactoring [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Audit teknis mengungkap celah di mana *catch-all IntegrityError* menyamarkan kegagalan constraint lain sebagai error email duplikat, dan query masih memakai gaya hybrid SQLAlchemy 1.x.
- **Plan:** Mengonversi seluruh query menjadi `db.scalar(select())`, menginspeksi error origin database untuk diferensiasi status code, memperketat regex seluler Indonesia, serta menambahkan validasi batas usia calon mahasiswa baru.
- **Act:** Mengedit berkas schema, service, exception handler, menambahkan test cases baru, mengeksekusi suite unit test (14/14 lolos), memperbarui dokumentasi perbaikan, dan mencatat riwayat ke log transparansi AI.
- **Reflect:** Kode yang baik tidak hanya berhasil menjalankan *happy path*, tetapi harus mampu menangani *edge cases* integritas dan menyajikan *error reporting* yang akurat tanpa membocorkan kelemahan sistem internal.

---

### Prompt #5 (versi: V5 - Penanganan Kasus Tepi Regex Nomor HP & Sanitasi Input Humanis)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Menyempurnakan penanganan kasus tepi nomor telepon seluler: mendukung nomor pascabayar 9 digit lawas (`081112345`), membersihkan pemisah humanis (spasi, strip, titik, kurung) via Pydantic pre-validator, serta memperluas suite pengujian otomatis hingga 17 unit test.
- **Prompt:**
  ```text
  saya mau kamu benerin terkait hal diatas, kemudian save di AI-Log dengan commit AI-Assisted
  ```
- **Output ringkas:**
  1. Sanitasi otomatis karakter pemisah pada `phone` via `@field_validator("phone", mode="before")` di [app/schemas/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/schemas/pmb.py) untuk membersihkan tanda hubung, spasi, titik, dan tanda kurung.
  2. Pembaruan pola regex menjadi `^(\+62|62|0)8[1-9][0-9]{5,10}$` yang mendukung nomor seluler 9 hingga 14 digit/karakter.
  3. Penambahan unit test baru di [tests/test_api_pmb.py](file:///home/zainun/git/istn/sevima-mini/tests/test_api_pmb.py) untuk menguji format nomor dengan tanda hubung, nomor 9 digit lawas, dan penolakan nomor dial-up `0809` (17 unit test lolos 100%).
  4. Pembaruan dokumentasi perbaikan di [perbaikan/minggu-03/README.md](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-03/README.md).
- **Keputusan Arsitektur Utama:**
  1. **Resilient Input Handling:** Pengguna yang mengetik nomor dengan format humanis (`0812-3456-7890` atau `+62 812 3456 7890`) tetap dilayani secara mulus karena sistem membersihkan tanda baca sebelum validasi regex dan penyimpanan ke basis data.
  2. **Inclusive Validation:** Kuantifier `{5,10}` mencegah terjadinya penolakan keliru (*false negative*) bagi pemegang nomor seluler lawas 9 digit tanpa membuka celah bagi nomor PSTN/bebas pulsa.
- **Commit terkait:** `3cba6cf` - `feat(schemas): handle phone edge cases with pre-sanitizer and regex range update [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Analisis kasus tepi regex mengungkap bahwa pola ketat tanpa sanitasi memicu *false negative* pada nomor dengan spasi/strip dan nomor pascabayar 9 digit yang sah di dunia nyata.
- **Plan:** Menambahkan pre-validator pembersih karakter sebelum validasi regex berjalan di Pydantic, melonggarkan batas minimum digit dari 6 ke 5 digit, serta memperbarui unit test.
- **Act:** Mengimplementasikan regex `^(\+62|62|0)8[1-9][0-9]{5,10}$` dan validator `sanitize_phone_number` di `app/schemas/pmb.py`, menambahkan 3 kasus uji baru di `tests/test_api_pmb.py`, memperbarui pesan error di `app/main.py`, dan mengeksekusi 17 unit test.
- **Reflect:** Validasi data yang ramah pengguna (*user-friendly validation*) harus bersifat *forgiving on input, strict on storage*—menerima variasi penulisan yang wajar dari manusia, membersihkannya secara otomatis, dan memastikan format yang disimpan ke basis data selalu bersih dan terstandarisasi.

---

### Prompt #6 (versi: V6 - Keputusan Arsitektur Opsi A: Override RequestValidationError ke 400 & Sinkronisasi Swagger UI)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Mengadopsi Opsi A untuk penanganan validasi Pydantic (mengubah HTTP 422 bawaan menjadi HTTP 400 Bad Request) sesuai dokumen spesifikasi tugas, serta menyelaraskan dokumentasi OpenAPI/Swagger UI dengan mengeliminasi skema status 422.
- **Prompt:**
  ```text
  Di FastAPI, kegagalan validasi Pydantic secara default menghasilkan 422.
  Tes di dokumen tugas saya mengharapkan 400 untuk nomor HP salah.
  Berikan dua opsi: (A) exception handler RequestValidationError yang
  mengubah menjadi 400, (B) tetap 422 dan menyesuaikan tes. Untuk tiap
  opsi: kode lengkap, kelebihan, kekurangan, dan dampak pada Swagger.
  Jangan memilihkan; saya yang memutuskan dan menulis di ADR.
  ```
  *(Dilanjutkan dengan persetujuan pengguna untuk mengadopsi Opsi A secara permanen)*.
- **Output ringkas:**
  1. Exception handler `@app.exception_handler(RequestValidationError)` pada [app/main.py](file:///home/zainun/git/istn/sevima-mini/app/main.py) mengembalikan HTTP 400 Bad Request dengan pesan humanis tanpa *stack trace*.
  2. Modifikasi generator skema `custom_openapi` di [app/main.py](file:///home/zainun/git/istn/sevima-mini/app/main.py) yang membersihkan status 422 bawaan FastAPI agar Swagger UI `/docs` konsisten 100% dengan respons runtime (hanya menampilkan status `201`, `400`, dan `409`).
  3. Deklarasi kontrak respons eksplisit `400` dan `409` pada decorator endpoint [app/routers/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/routers/pmb.py).
  4. Pencatatan pembaruan pada [perbaikan/minggu-03/README.md](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-03/README.md).
- **Keputusan Arsitektur Utama:**
  1. **Kepatuhan Kontrak Dokumen Tugas:** Opsi A dipilih agar sistem mematuhi ekspektasi penilaian tugas akademik yang mensyaratkan kode respons `HTTP 400` untuk input format nomor HP atau data registrasi yang salah.
  2. **Eliminasi Inkonsistensi Swagger:** Secara bawaan di FastAPI, pengubahan status melalui exception handler tidak otomatis mengubah skema OpenAPI. Dengan mengimplementasikan `custom_openapi()`, tampilan Swagger UI disinkronkan secara total sehingga tidak menampilkan status 422 yang sudah tidak lagi dipakai.
- **Commit terkait:** `11ab6a9` - `feat(api): adopt Option A overriding RequestValidationError to 400 with Swagger sync [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Terdapat diskrepansi antara konvensi modern FastAPI (HTTP 422) dengan naskah spesifikasi tugas yang mengasumsikan HTTP 400 untuk format input tidak valid. Selain itu, mengubah exception handler di FastAPI tanpa memodifikasi skema OpenAPI meninggalkan dokumentasi Swagger yang tidak sinkron.
- **Plan:** Mengimplementasikan Opsi A secara paripurna: memasang *exception interceptor* untuk runtime HTTP 400, sekaligus mengintersep generator OpenAPI agar skema dokumentasi Swagger `/docs` mencerminkan kontrak status respons yang sesungguhnya.
- **Act:** Mengonfigurasi `validation_exception_handler` dan `custom_openapi` di `app/main.py`, menambahkan metadata `responses` di `app/routers/pmb.py`, memverifikasi 17 unit test lolos 100%, serta mendokumentasikan keputusan arsitektur.
- **Reflect:** Keputusan arsitektur (ADR) yang matang harus memperhitungkan keselarasan antara *runtime behavior* dengan *documentation contracts*. Menyelaraskan skema OpenAPI saat melakukan override exception handler framework mencegah kebingungan tim frontend dan penguji API.

---

### Prompt #7 (versi: V7 - Penerbitan Dokumen Resmi ADR-003 Format PDF)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Menyusun dokumen Architecture Decision Record (ADR-003) dalam format PDF resmi untuk iterasi Minggu ke-3 yang mendokumentasikan keputusan standardisasi validasi klien (HTTP 400 vs 422), sinkronisasi Swagger UI, strategi validasi pertahanan berlapis (*Defense-in-Depth*), penegakan kunci asing SQLite, urutan aman rollback Alembic, dan privasi data calon mahasiswa (*Privacy by Design*).
- **Prompt:**
  ```text
  oke buatkan ADR dengan format PDF untuk minggu ke 3
  ```
- **Output ringkas:**
  1. Dokumen keputusan arsitektur resmi [documents/ADR-003.pdf](file:///home/zainun/git/istn/sevima-mini/documents/ADR-003.pdf) setebal 5 halaman berstandar A4 yang dihasilkan secara otomatis menggunakan engine LibreOffice headless.
  2. Struktur ADR mencakup 7 bagian komprehensif: Konteks (7 isu kritis), Alternatif & Trade-off (Opsi A terpilih vs Opsi B ditolak), Keputusan (5 pilar teknis termasuk matriks pertahanan berlapis), Konsekuensi (positif & trade-offs), Pola Desain yang Diterapkan, Catatan Peran AI & Verifikasi Kritis, serta Referensi Terkait.
  3. Pembaruan tautan dan katalog dokumentasi di [README.md](file:///home/zainun/git/istn/sevima-mini/README.md), [perbaikan/README.md](file:///home/zainun/git/istn/sevima-mini/perbaikan/README.md), dan [perbaikan/minggu-03/README.md](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-03/README.md).
- **Keputusan Arsitektur Utama:**
  1. **Dokumentasi Formal Berkelanjutan:** ADR-003 melengkapi rangkaian keputusan arsitektur sebelumnya (ADR-001 pemecahan relasi M:N Enrollment dan ADR-002 dekomposisi 7 service domain).
  2. **Justifikasi Tertulis Deviasi Framework:** Mendokumentasikan secara formal alasan pemilihan Opsi A (override 400 & penghapusan 422 pada OpenAPI) agar arsitektur tetap transparan, dapat dipelihara (*maintainable*), dan dapat diaudit oleh pihak penguji.
- **Commit terkait:** `98c2ec5` - `docs(adr): create ADR-003 PDF document for Week 3 architectural decisions [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Pengambilan keputusan teknis seperti pengubahan exception handler, konfigurasi koneksi driver basis data, dan urutan DDL migrasi memerlukan justifikasi tertulis yang kokoh agar tidak dianggap sebagai anomali kode biasa.
- **Plan:** Menyusun dokumen ADR-003 berformat PDF dengan standar tata letak profesional A4 yang memuat konteks teknis, perbandingan trade-off alternatif, keputusan implementasi berlapis, konsekuensi sistemik, pola arsitektur, dan transparansi peran AI.
- **Act:** Menulis struktur dokumen ADR lengkap, merender ke PDF menggunakan LibreOffice headless, memverifikasi keterbacaan tipografi dan pemisahan halaman (5 halaman rapi tanpa teks terputus), memperbarui daftar ADR di README, dan mencatat log penggunaan AI.
- **Reflect:** Dokumentasi arsitektur berbentuk ADR PDF yang rapi menjadi artefak audit yang sangat bernilai tinggi dalam rekayasa perangkat lunak skala enterprise, menjamin setiap keputusan teknis memiliki rekam jejak rasional yang teruji.

---

## AI Usage Log: Minggu 4

### Prompt #1 (versi: V1 - Implementasi Generator NIM Multi-Worker, Model NimCounter, Migrasi Alembic, & Penanganan Konkurensi)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Mengimplementasikan fungsi `generate_nim` multi-worker dengan database row lock (`SELECT ... FOR UPDATE`), model `NimCounter` berbasis SQLAlchemy 2.0, skrip migrasi terkelola Alembic, mitigasi race condition inisialisasi awal via savepoint, penanganan `IntegrityError` dengan rollback & retry hingga 3 kali, serta integrasi endpoint persetujuan pendaftar PMB.
- **Prompt:**
  ```text
  Anda adalah backend engineer Python senior.

  Konteks: modul PMB "SEVIMA Mini". Stack: FastAPI, SQLAlchemy 2 (Mapped,
  mapped_column, select() gaya 2.0), database MySQL (InnoDB) di produksi dan
  SQLite di tes. Aplikasi berjalan dengan BANYAK WORKER (bukan satu proses),
  jadi JANGAN pakai threading.Lock di Python.

  Buat fungsi generate_nim(db, tahun, kode_prodi) -> str:
  - Format: 4 digit tahun + 3 digit kode prodi + 4 digit nomor urut
    (zero padding), tanpa strip. Contoh: 2025001001.
  - Nomor urut dihitung ulang per kombinasi (tahun, kode_prodi), mulai dari 1.
  - Gunakan tabel nim_counter (PK gabungan tahun + kode_prodi, kolom last_number)
    dengan SELECT ... FOR UPDATE (row lock) di database.
  - Fungsi TIDAK melakukan commit sendiri (cukup flush); transaksi milik endpoint.
  - Batas nomor urut 9999; lewat batas -> raise error.
  - Tambahkan unique constraint pada kolom nim, dan jelaskan cara menangani
    IntegrityError dengan rollback dan retry maksimal 3 kali.
  - Jelaskan: apa yang terjadi jika dua request datang bersamaan? Kapan kunci
    dilepas?

  Format output: kode fungsi + model NimCounter + migrasi Alembic untuk
  tabel nim_counter, lalu penjelasan singkat.
  ```
- **Output ringkas:**
  1. Model deklaratif ORM `NimCounter` di [app/models/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/models/pmb.py) dengan *Composite Primary Key* `(tahun, kode_prodi)` dan kolom `last_number` (Integer, default 0).
  2. Skrip migrasi terkelola di [app/alembic/versions/20261114_0002_create_nim_counter.py](file:///home/zainun/git/istn/sevima-mini/app/alembic/versions/20261114_0002_create_nim_counter.py) dengan fungsi DDL `upgrade()` dan `downgrade()`.
  3. Implementasi fungsi `generate_nim` pada [app/services/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/services/pmb.py) yang menggunakan kueri modern `select(NimCounter).where(...).with_for_update()` (row-level X-lock di InnoDB), penanganan inisialisasi awal konkuren via `with db.begin_nested():` (SAVEPOINT), validasi kuota 9999 (`NimLimitExceededError`), dan eksekusi `db.flush()` tanpa commit internal.
  4. Implementasi fungsi `approve_calon_mahasiswa` dan rute endpoint `POST /api/pmb/calon-mahasiswa/{calon_id}/approve` di [app/routers/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/routers/pmb.py) dengan pola penanganan `IntegrityError` / `OperationalError` melalui `db.rollback()` dan percobaan ulang (*retry*) maksimal 3 kali.
  5. Suite pengujian unit otomatis di [tests/test_nim_counter.py](file:///home/zainun/git/istn/sevima-mini/tests/test_nim_counter.py) mencakup 9 skenario uji (format 11 digit zero-padded, isolasi counter per tahun/prodi, batas 9999, non-commit flush, idempotensi approval, retry IntegrityError, dan endpoint TestClient).
  6. Dokumentasi komprehensif analisis konkurensi, siklus kunci InnoDB, dan spesifikasi arsitektur di [perbaikan/minggu-04/README.md](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-04/README.md) dan sinkronisasi [perbaikan/README.md](file:///home/zainun/git/istn/sevima-mini/perbaikan/README.md) serta [README.md](file:///home/zainun/git/istn/sevima-mini/README.md).
- **Keputusan Arsitektur Utama:**
  1. **Delegasi Serialisasi ke DBMS (Eliminasi `threading.Lock`):** Pada arsitektur multi-worker di mana tiap worker berjalan sebagai proses OS terpisah, penjaminan urutan dan keunikan harus dilakukan di level DBMS melalui row-level lock (`SELECT ... FOR UPDATE`), bukan in-memory lock aplikasi.
  2. **Boundary Transaksi Bersih (No Internal Commit):** `generate_nim` mematuhi prinsip transaksi atomik dengan hanya memanggil `db.flush()`. Endpoint pemanggil memiliki kendali penuh untuk melakukan commit atau rollback jika terjadi kegagalan pada langkah bisnis selanjutnya.
  3. **Mitigasi Race Condition Inisialisasi Counter:** Penggunaan nested transaction / savepoint saat baris counter pertama kali dimasukkan mencegah timbulnya deadlock antar-worker akibat gap-locking di MySQL InnoDB.
  4. **Resilient Retry Loop:** Mengamankan transaksi persetujuan pendaftar dengan loop retry maksimal 3 kali dan `db.rollback()` segera untuk membebaskan lock dan membersihkan state session.
- **Commit terkait:** `3d30516` - `feat(pmb): implement multi-worker NIM generator with row lock, NimCounter model, and retry mechanism [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Pada aplikasi multi-worker, penomoran berurutan rawan memicu duplikasi akibat race condition jika mengandalkan in-memory lock. Selain itu, fungsi penomoran yang melakukan commit mandiri merusak prinsip atomisitas transaksi endpoint.
- **Plan:** Merancang tabel `nim_counter` dengan composite primary key `(tahun, kode_prodi)`, memanfaatkan `SELECT ... FOR UPDATE` untuk serialisasi row-level di InnoDB (dan kompatibel aman dengan SQLite pengujian), menerapkan flush-only dalam fungsi generator, serta membungkus alur approval dengan mekanisme retry 3 kali.
- **Act:** Mengimplementasikan model deklaratif ORM `NimCounter`, membuat migrasi Alembic `20261114_0002`, menulis fungsi `generate_nim` dan `approve_calon_mahasiswa`, mengekspos endpoint FastAPI, menambahkan 9 unit test komprehensif (seluruh 26 unit test lolos 100%), serta mendokumentasikan analisis konkurensi di folder perbaikan Minggu 4.
- **Reflect:** Menyerahkan tanggung jawab penguncian konkurensi ke database engine dan menjaga boundary transaksi tetap di tangan endpoint menghasilkan sistem backend yang *robust*, terhindar dari nomor urut bolong/duplikat, serta siap dijalankan pada skala produksi multi-worker.

---

### Prompt #2 (versi: V2 - State Machine Transisi PMB: PUT Approve & Reject, Idempotensi, & Thin Router)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Mengimplementasikan mesin transisi status pendaftaran (*State Machine*) untuk calon mahasiswa melalui endpoint `PUT /api/pmb/approve/{id}` dan `PUT /api/pmb/reject/{id}`, menjamin idempotensi operasi, mengunci baris pendaftar via `with_for_update()`, memvalidasi format kode program studi wajib 3 digit angka, melakukan *single-commit transaction*, mengisolasi aturan bisnis pada `PMBService`, serta menyaring data pribadi pada skema output DTO.
- **Prompt:**
  ```text
  Konteks: berikut model, skema, dan generate_nim saya:

  Buat endpoint PUT /api/pmb/approve/{id} dan PUT /api/pmb/reject/{id}:
  - State machine: pending -> approved/rejected; approved dan rejected final.
  - Approve: ambil pendaftar dengan with_for_update; 404 jika tidak ada;
    jika sudah approved kembalikan 200 + NIM lama TANPA memanggil generator
    (idempotent); jika rejected -> 409; jika kode prodi bukan 3 digit atau
    prodi tidak ditemukan -> 400; catat approved_at (UTC); panggil generate_nim;
    commit SEKALI di akhir (satu transaksi).
  - Reject: hanya dari pending; approved -> 409; rejected -> 200 (idempotent).
  - Aturan transisi diletakkan di PMBService, router tetap tipis.
  - Respons memakai skema Pydantic khusus output (jangan bocorkan data pribadi).
  ```
- **Output ringkas:**
  1. Lapisan domain service `PMBService` pada [app/services/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/services/pmb.py) yang mengimplementasikan method `approve()` dan `reject()` dengan penegakan state machine, kueri `select(CalonMahasiswa).with_for_update()`, verifikasi eksistensi dan validasi 3 digit angka kode prodi (HTTP 400), pencatatan timestamp `approved_at` berbasis UTC, pencegahan pemanggilan generator NIM ganda pada kondisi idempotent, dan *single commit* di akhir alur.
  2. Implementasi router tipis (*thin controller*) di [app/routers/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/routers/pmb.py) untuk rute `PUT /api/pmb/approve/{id}` dan `PUT /api/pmb/reject/{id}` dengan dependency injection `get_db` dan penanganan kode status 200, 400, 404, dan 409.
  3. Pemeliharaan skema Pydantic output `PendaftarOut` pada [app/schemas/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/schemas/pmb.py) yang secara ketat menyaring data privat (`alamat` dan `tanggal_lahir`).
  4. Suite pengujian otomatis baru di [tests/test_state_machine.py](file:///home/zainun/git/istn/sevima-mini/tests/test_state_machine.py) dengan 9 skenario uji (transisi pending->approved, idempotensi approve tanpa generator, penolakan approve dari rejected -> 409, penolakan kode prodi non-3 digit angka -> 400, 404 not found, transisi pending->rejected, idempotensi reject, penolakan reject dari approved -> 409, dan pengujian penyaringan data pribadi). Seluruh **35 unit test lolos 100%**.
  5. Pembaruan dokumentasi perbaikan di [perbaikan/minggu-04/README.md](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-04/README.md) dan [README.md](file:///home/zainun/git/istn/sevima-mini/README.md).
- **Keputusan Arsitektur Utama:**
  1. **Strict State Machine (Terminal States):** Status `approved` dan `rejected` bersifat terminal. Upaya merusak state (misal menolak mahasiswa yang sudah ber-NIM atau menyetujui mahasiswa yang sudah ditolak) digagalkan di lapisan service dengan HTTP 409 Conflict.
  2. **True Idempotency:** Memanggil approve berulang kali pada calon yang sudah approved tidak akan mengonsumsi nomor urut NIM baru dari database counter (`last_number` tidak bertambah), melainkan langsung mengembalikan data dan NIM eksisting dengan HTTP 200 OK.
  3. **Integritas Format Kode Prodi:** Penegakan bahwa kode prodi wajib terdiri dari 3 digit angka (`isdigit()` dan `len == 3`) mencegah terbitnya NIM berformat salah atau tercampur huruf saat registrasi disetujui.
  4. **Pemisahan Peran Arsitektural (Separation of Concerns):** Seluruh aturan transisi dan transaksi diisolasi di dalam `PMBService`, menjaga router tetap deklaratif dan ramping.
- **Commit terkait:** `45e90b4` - `feat(pmb): implement state machine PUT approve and reject endpoints with idempotency and thin router [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Siklus hidup pendaftaran rentan terhadap inkonsistensi data jika transisi status tidak memiliki aturan terminal yang tegas (misal terjadi pergantian bolak-balik antara approved dan rejected) atau jika operasi approval berulang menyebabkan pemborosan nomor urut NIM akibat generator yang terus dipanggil tanpa proteksi idempotensi.
- **Plan:** Membangun *State Machine* terpusat pada `PMBService` dengan exclusive lock `with_for_update()`, mendefinisikan rute idempotent untuk `PUT /approve/{id}` dan `PUT /reject/{id}`, memvalidasi eksistensi dan format 3 digit kode prodi, memastikan single transaction commit, dan memverifikasi proteksi privasi pada DTO output.
- **Act:** Mengimplementasikan method `PMBService.approve` dan `PMBService.reject`, menambahkan handler route pada `app/routers/pmb.py`, menyusun 9 unit test baru di `tests/test_state_machine.py`, mengeksekusi suite unit test (35/35 lolos), serta memperbarui dokumen perbaikan dan log AI.
- **Reflect:** Mengombinasikan state machine berbasis transisi ketat, row locking, dan idempotensi menghasilkan API yang aman terhadap *concurrency bugs*, stabil saat terjadi *network retries* dari klien, serta mematuhi prinsip kebersihan arsitektur rekayasa perangkat lunak modern.

---

### Prompt #3 (versi: V3 - Penyelarasan Validasi Kode Prodi 3 Karakter Alfanumerik pada Approval PMB)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Mengatasi kendala penolakan validasi HTTP 400 saat menyetujui calon mahasiswa dengan kode prodi 'TIF' (Teknik Informatika). Menyelaraskan aturan validasi agar menerima kode prodi 3 karakter alfanumerik (`isalnum()` dan `len == 3`, seperti 'TIF', 'SIF', '001') sesuai model basis data `ProgramStudi`, sembari tetap menolak kode yang panjangnya bukan 3 karakter.
- **Prompt:**
  ```text
  terdapat error pada approve 
  {
    "detail": "Kode program studi 'TIF' tidak valid. Kode prodi harus terdiri dari 3 digit angka."
  }
  padahal saya mengguanakan data dibawah ini dan ketika register itu berhasil
  {
    "nama_lengkap": "Test tujuh",
    "email": "test.7@example.com",
    "phone": "081234567890",
    "tanggal_lahir": "2005-08-17",
    "alamat": "Jl. Lenteng Agung No. 10, Jakarta Selatan",
    "program_studi_id": 1,
    "jalur_masuk_id": 1
  }
  ```
- **Output ringkas:**
  1. Pembaruan logika validasi pada `PMBService.approve` di [app/services/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/services/pmb.py): Mengganti pengecekan `isdigit()` menjadi `isalnum()` dan `len == 3`, sehingga kode prodi alfabetik 3 karakter seperti `'TIF'` (Teknik Informatika) diterima secara sah dan menghasilkan NIM (misal `2026TIF0001`).
  2. Penyesuaian skenario pengujian di [tests/test_state_machine.py](file:///home/zainun/git/istn/sevima-mini/tests/test_state_machine.py) untuk memastikan prodi `'TIF'` berhasil disetujui (HTTP 200 OK), sementara kode prodi non-3 karakter (misal `'12'` atau `'1234'`) tetap ditolak dengan HTTP 400 Bad Request.
  3. Pembaruan data dan eksekusi approval langsung pada ID 7 di basis data lokal `sevima_mini.db` (NIM `2026TIF0003` terbit dengan status `approved`).
  4. Pembaruan dokumentasi perbaikan di [perbaikan/minggu-04/README.md](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-04/README.md).
- **Keputusan Arsitektur Utama:**
  - **Keselarasan Domain Data (Domain Alignment):** Menghilangkan asumsi sempit bahwa "3 digit" harus selalu berupa angka desimal (`0-9`). Pada sistem informasi akademik Indonesia dan skema `ProgramStudi` proyek, kode program studi dirancang sebagai string 3 karakter alfanumerik (misal `'TIF'`, `'SIF'`, `'ARS'`). Mengizinkan `isalnum()` menjaga kompatibilitas total antara alur pendaftaran dan alur penerbitan NIM.
- **Commit terkait:** `871cc7a` - `fix(pmb): support 3-character alphanumeric prodi codes in PMB approval [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Terdapat diskrepansi di mana pendaftaran calon mahasiswa dengan `program_studi_id: 1` (`'TIF'`) berhasil disimpan pada `POST /register`, namun gagal pada `PUT /approve` karena validasi service secara kaku memeriksa `isdigit()`.
- **Plan:** Mengubah validasi pada `PMBService.approve` dari `isdigit()` menjadi `len(kode_clean) == 3 and kode_clean.isalnum()`, memperbarui pengujian otomatis, dan memvalidasi langsung pada data pengujian pengguna.
- **Act:** Mengedit `app/services/pmb.py` dan `tests/test_state_machine.py`, memverifikasi seluruh 35 unit test lolos 100%, mengeksekusi approve pada pendaftar ID 7, dan memperbarui dokumentasi log AI.
- **Reflect:** Konsistensi antarmuka (*interface consistency*) antar-tahapan proses bisnis sangat krusial. Validasi pada tahap lanjutan (seperti approval) tidak boleh menolak data yang telah dinyatakan valid dan lolos pada tahap penerimaan awal (*registration*).

---

### Prompt #4 (versi: V4 - Implementasi Endpoint GET Status Pendaftar & Agregasi Statistik PMB Database-Level)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Membangun endpoint `GET /api/pmb/status/{id}` dengan penyaringan data pribadi yang ketat (`PendaftarStatusOut`) dan `GET /api/pmb/stats` yang menghitung agregasi pendaftar per status, per program studi, dan per jalur masuk langsung di level basis data menggunakan SQLAlchemy 2.0 (`select`, `func.count`, `outerjoin`), memastikan program studi dan jalur masuk tanpa pendaftar tetap tampil dengan angka 0.
- **Prompt:**
  ```text
  Buat endpoint:
  1. GET /api/pmb/status/{id}: 404 jika tidak ada; respons Pydantic khusus
     output tanpa data pribadi yang tidak perlu.
  2. GET /api/pmb/stats: jumlah pendaftar per status, per program studi,
     dan per jalur masuk. Hitung di database dengan GROUP BY (jangan ambil
     semua baris lalu hitung di Python). Gunakan outer join agar program
     studi dan jalur masuk tanpa pendaftar tetap tampil dengan angka 0.
  Gunakan SQLAlchemy 2.0 (select, func.count, outerjoin).
  ```
- **Output ringkas:**
  1. Skema DTO baru pada [app/schemas/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/schemas/pmb.py): `PendaftarStatusOut` (menghilangkan `email`, `phone`, `alamat`, dan `tanggal_lahir`) serta `PMBStatsResponse`, `ProdiStats`, dan `JalurStats`.
  2. Lapisan service pada [app/services/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/services/pmb.py):
     - `PMBService.get_status()`: kueri seleksi berdasarkan ID dengan HTTP 404 jika tidak ditemukan.
     - `PMBService.get_stats()`: eksekusi agregasi basis data dengan kueri SQLAlchemy 2.0 `select().group_by()` untuk status, serta `select(...).outerjoin(CalonMahasiswa, ...).group_by()` pada `ProgramStudi` dan `JalurMasuk` menggunakan `func.count(CalonMahasiswa.id)` untuk menjamin angka 0 pada relasi kosong.
  3. Rute controller pada [app/routers/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/routers/pmb.py) untuk `GET /api/pmb/status/{id}` dan `GET /api/pmb/stats`.
  4. Suite pengujian otomatis baru di [tests/test_status_and_stats.py](file:///home/zainun/git/istn/sevima-mini/tests/test_status_and_stats.py) dengan 3 skenario uji komprehensif. Seluruh **38 unit test proyek lolos 100%**.
  5. Pembaruan dokumentasi di [perbaikan/minggu-04/README.md](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-04/README.md) dan [README.md](file:///home/zainun/git/istn/sevima-mini/README.md).
- **Keputusan Arsitektur Utama:**
  1. **Agregasi Murni Mesin Basis Data (Query Efficiency):** Menghindari pembebanan memori aplikasi dengan tidak menarik ribuan baris rekaman ke Python. Penghitungan `func.count()` langsung diolah oleh mesin SQL secara terindeks.
  2. **Penghitungan Akurat Outer Join:** Menggunakan `func.count(CalonMahasiswa.id)` dan BUKAN `func.count(*)` saat melakukan `outerjoin`. `func.count(*)` akan menghitung baris hasil join bernilai NULL sebagai 1, sedangkan `func.count(column)` secara presisi mengembalikan 0 untuk relasi tanpa record anak.
  3. **Privacy by Design pada Status Check:** Endpoint status publik tidak mengekspos nomor kontak atau alamat fisik pendaftar, hanya menampilkan nomor pendaftaran, nama, prodi, jalur, status kelulusan, dan NIM.
- **Commit terkait:** `d0b6841` - `feat(pmb): implement status check and stats endpoints with database-level outerjoin aggregation [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Penarikan seluruh data tabel ke memori aplikasi untuk penghitungan analitik menimbulkan penurunan performa drastis (*memory bloating* dan O(N) komputasi aplikasi). Selain itu, pengecekan status publik rawan membocorkan privasi jika menggunakan DTO pendaftaran lengkap.
- **Plan:** Menyusun query agregasi murni database menggunakan `GROUP BY` dan `outerjoin` dengan `func.count(CalonMahasiswa.id)` agar entitas kosong bernilai 0, merancang DTO output protektif tanpa informasi kontak/alamat, dan mengisolasi logika pada `PMBService`.
- **Act:** Mengimplementasikan skema DTO, query agregasi di service layer, router tipis, 3 unit test baru (38/38 lolos), dan memperbarui dokumentasi teknis.
- **Reflect:** Mendelegasikan operasi analitik ke kemampuan relasional basis data (*push computing to data*) adalah praktik terbaik rekayasa perangkat lunak untuk menjaga skalabilitas aplikasi dan kestabilan penggunaan sumber daya server.

---

### Prompt #5 (versi: V5 - Suite Pengujian Modern Pytest dengan Fixtures In-Memory StaticPool & Pola AAA)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Menyusun suite pengujian otomatis modern menggunakan framework `pytest` dengan pemusatan fixture pada `conftest.py` berbasis SQLite in-memory (`StaticPool`, `check_same_thread=False`), fixture `db` (`create_all` & `drop_all`), fixture `client` dengan penanganan `dependency_overrides` terisolasi, dan fixture `prodi_ti` (kode 001). Menerapkan pola pengujian Arrange-Act-Assert (AAA), fungsi pembantu `daftar(email, ...)`, data dummy `@example.com`, serta pengujian ketat registrasi 201, email ganda 409, regex NIM 11 digit sekuensial, idempotensi counter approval (nomor urut tidak meloncat), validasi format nomor HP 400 (ADR-003), 404 not found, dan 409 rejected.
- **Prompt:**
  ```text
  Buat tes pytest untuk modul PMB dengan fixture di conftest.py:
  - Engine SQLite in-memory (StaticPool, check_same_thread=False),
    fixture db (create_all / drop_all dengan yield), fixture client
    dengan dependency_overrides untuk get_db (dibersihkan setelah tes),
    dan fixture prodi_ti (Teknik Informatika, kode 001).
  - Tes: register sukses (201), email ganda (409), approve generate NIM
    (format regex 11 digit dan berurutan), approve idempotent (dua kali,
    NIM sama, pendaftar berikutnya nomor 2 bukan 3), format HP salah
    ([400 atau 422 sesuai keputusan saya]), approve ID tidak ada (404),
    approve pendaftar rejected (409).
  - Gunakan pola Arrange-Act-Assert, fungsi pembantu daftar(email), dan data
    dummy (email @example.com).
  ```
- **Output ringkas:**
  1. Berkas konfigurasi fixture terpusat [tests/conftest.py](file:///home/zainun/git/istn/sevima-mini/tests/conftest.py):
     - Engine SQLite `:memory:` dengan `StaticPool` dan `connect_args={"check_same_thread": False}`.
     - Event listener `PRAGMA foreign_keys = ON;`.
     - Fixture `db`: siklus `create_all` $\rightarrow$ `yield session` $\rightarrow$ `drop_all`.
     - Fixture `client`: membungkus `TestClient(app)` dengan pembersihan otomatis `app.dependency_overrides.clear()`.
     - Fixture `prodi_ti`: entitas Program Studi Teknik Informatika dengan kode `'001'`.
     - Fixture `jalur_snbp`: entitas jalur masuk default SNBP.
  2. Berkas pengujian [tests/test_pmb_pytest.py](file:///home/zainun/git/istn/sevima-mini/tests/test_pmb_pytest.py) dengan fungsi pembantu `daftar()` dan 7 fungsi uji berbasis pola AAA:
     - `test_register_sukses` (201)
     - `test_register_email_ganda` (409)
     - `test_approve_generate_nim` (200, regex 11 digit `^\d{4}001\d{4}$`, urut 0001)
     - `test_approve_idempotent` (approve 2x tetap 0001, pendaftar berikutnya bernomor urut 2 bukan 3)
     - `test_register_format_hp_salah` (400 Bad Request sesuai keputusan arsitektur Opsi A / ADR-003)
     - `test_approve_id_tidak_ada` (404 Not Found)
     - `test_approve_pendaftar_rejected` (409 Conflict)
  3. Konfigurasi [pytest.ini](file:///home/zainun/git/istn/sevima-mini/pytest.ini) dengan `pythonpath = .` dan `testpaths = tests`.
  4. Seluruh pengujian lolos 100% (**45/45 tests passed** pada runner pytest).
  5. Pembaruan dokumentasi di [perbaikan/minggu-04/README.md](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-04/README.md) dan [README.md](file:///home/zainun/git/istn/sevima-mini/README.md).
- **Keputusan Arsitektur Utama:**
  1. **Koneksi Persisten Bersama via `StaticPool`:** Pada database in-memory SQLite (`:memory:`), setiap koneksi baru secara default akan membuka instance memori kosong yang berbeda. Penggunaan `StaticPool` mengunci single connection yang persisten dan aman multi-thread/session, sehingga data yang diisi oleh satu fixture dapat dibaca secara andal oleh dependensi lain dalam satu siklus pengujian.
  2. **Isolasi Mutlak per Test:** Kombinasi `create_all`/`drop_all` per test pada fixture `db` dan `dependency_overrides.clear()` pada fixture `client` mencegah *state leak* atau efek samping (*side effects*) antar-tes.
  3. **Verifikasi Non-Leaking Counter pada Idempotensi:** Pengujian secara eksplisit menguji pendaftar kedua setelah pendaftar pertama diapprove dua kali, membuktikan bahwa generator NIM tidak membuang nomor urut database.
- **Commit terkait:** `4e1a741` - `test(pmb): implement pytest test suite with StaticPool in-memory fixtures and AAA pattern [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Pengujian unit berbasis `unittest.TestCase` konvensional memerlukan banyak boilerplate setup/teardown manual dan rawan benturan koneksi saat berhadapan dengan dependency injection FastAPI dan database in-memory.
- **Plan:** Membangun konfigurasi Pytest yang modular dengan fixture dependency injection di `conftest.py`, memanfaatkan `StaticPool` untuk stabilitas in-memory SQLite, menyusun fungsi pembantu pendaftaran, dan menerapkan pola AAA secara konsisten.
- **Act:** Mengimplementasikan `tests/conftest.py`, `tests/test_pmb_pytest.py`, `pytest.ini`, memverifikasi seluruh 45 pengujian lolos dalam 2.5 detik, serta memperbarui dokumentasi proyek dan log AI.
- **Reflect:** Pengujian otomatis yang baik tidak hanya memvalidasi fungsionalitas dasar, tetapi harus mampu membuktikan integritas non-fungsional (seperti invariansi counter konkurensi pada operasi idempotent) dengan kode tes yang bersih, deklaratif, dan mudah dipelihara.

---

### Prompt #6 (versi: V6 - Perbaikan Arsitektur Konkurensi Database: Mitigasi Gap-Lock Deadlock, Atomic Upsert, Transaksi Konsisten, & Self-Healing Idempotensi)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Menindaklanjuti hasil tinjauan kritis mendalam terhadap kelemahan konkurensi, race condition, batas transaksi, dan locking database pada fungsi `generate_nim` dan endpoint approval PMB:
  1. Mengeliminasi celah Gap-Lock Deadlock (InnoDB MySQL Error 1213) saat baris counter pertama dibuat secara konkuren dengan menerapkan atomic native UPSERT (`INSERT ... ON DUPLICATE KEY UPDATE` / `ON CONFLICT DO NOTHING`) sebelum pemanggilan `SELECT ... FOR UPDATE`.
  2. Menegakkan urutan penguncian global yang seragam (`CalonMahasiswa` -> `NimCounter`) dan menunda pemanggilan `generate_nim` ke milidetik terakhir sebelum commit untuk meminimalkan durasi lock contention.
  3. Menyediakan fleksibilitas batas transaksi (`auto_commit: bool = True`) pada `PMBService.approve` dan `PMBService.reject` untuk mendukung composability dalam batch unit-of-work.
  4. Menerapkan pola *self-healing* pada alur idempotensi approval jika mendeteksi calon berstatus `approved` namun `nim` kosong (`None`).
  5. Memperbaiki dan menstabilkan mekanisme retry loop hingga 3 kali dengan exponential backoff dan rollback atomik.
- **Prompt:**
  ```text
  Tinjau kode generate_nim dan endpoint approve di atas. Sebutkan kelemahan
  terbesar yang berkaitan dengan: race condition, idempotency, batas transaksi
  (commit di tempat yang benar), penggunaan threading.Lock yang keliru untuk
  multi-worker, perbedaan locking SQLite vs MySQL, dan celah saat dua admin
  membuat baris counter pertama bersamaan. Urutkan dari yang paling berisiko.
  Jangan memperbaiki dulu, hanya kritik.

  [Dilanjutkan instruksi pengguna:]
  oke kamu perbaiki terkait masalah diatas, kemudian commit dan save ai-usage-log
  ```
- **Output ringkas:**
  1. Refactoring fungsi `generate_nim` pada [app/services/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/services/pmb.py):
     - Menambahkan inisialisasi native atomic UPSERT berbasis dialek SQL (`mysql_insert.on_duplicate_key_update` pada MySQL dan `sqlite_insert.on_conflict_do_nothing` pada SQLite) sebelum eksekusi `select(NimCounter)...with_for_update()`.
     - Memastikan kueri `FOR UPDATE` hanya mengambil *Record Lock* murni pada baris yang sudah terdaftar, secara permanen melenyapkan celah Gap-Lock Deadlock (MySQL Error 1213).
  2. Peningkatan arsitektur pada `PMBService.approve` & `PMBService.reject` di [app/services/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/services/pmb.py):
     - Parameter opsional `auto_commit: bool = True` untuk kontrol transaksi fleksibel.
     - Penataan urutan penguncian: `CalonMahasiswa` dikunci di awal, validasi eksistensi dan kode prodi dieksekusi secara *fail-fast*, lalu `generate_nim` dikunci dan dieksekusi tepat sebelum commit/flush.
     - Pengecekan idempotensi disempurnakan dengan *self-healing*: `if calon.status == StatusPMB.APPROVED and calon.nim: return calon`. Jika `nim` kosong, alur menerbitkan NIM dan memulihkan konsistensi data.
     - Penyesuaian retry loop agar selalu mencoba penuh hingga `max_retries` kali (3 kali) sebelum melemparkan HTTP 409 Conflict.
  3. Penambahan skenario uji unit otomatis baru pada [tests/test_state_machine.py](file:///home/zainun/git/istn/sevima-mini/tests/test_state_machine.py):
     - `test_10_approve_self_healing_when_approved_without_nim`: Memverifikasi pemulihan otomatis data anomali status approved tanpa NIM.
  4. Verifikasi seluruh suite pengujian proyek: **46/46 tests passed pada pytest** dan **39/39 tests passed pada unittest**.
  5. Pembaruan dokumentasi komprehensif analisis konkurensi di [perbaikan/minggu-04/README.md](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-04/README.md).
- **Keputusan Arsitektur Utama:**
  1. **Atomic Pre-Insert / Upsert Sebelum Record Locking:** Mencegah terjadinya Gap Lock di MySQL InnoDB ketika kueri `FOR UPDATE` menyasar nilai PK yang belum ada di tabel. Dengan memastikan baris sudah ada via atomic upsert, lock yang terbentuk di InnoDB adalah Record Lock murni (X-Lock), melenyapkan kemungkinan deadlock antar-insert intention locks.
  2. **Consistent Lock Ordering & Short Lock Duration:** Menghindari *deadlock cycle* dengan menegakkan hierarki kunci: induk data pendaftar (`CalonMahasiswa`) dikunci pertama kali, diikuti baris counter urutan (`NimCounter`) tepat sebelum transaksi diakhiri.
  3. **Resilient Data Self-Healing:** Melindungi sistem dari anomali data riil di produksi (seperti kegagalan transaksi lama yang meninggalkan record tanpa nomor urut) dengan secara aktif memperbaiki inkonsistensi saat operasi approve dipanggil ulang.
- **Commit terkait:** `7377bf9` - `fix(pmb): resolve critical concurrency flaws, gap-lock deadlock, and self-healing idempotency [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Tinjauan mendalam membuktikan bahwa penguncian record non-eksis pada MySQL InnoDB memicu Gap Locking yang rentan memicu deadlock (MySQL Error 1213) jika dua worker concurrent menginisialisasi counter prodi baru bersamaan. Selain itu, pengecekan idempotensi yang naif tidak mampu memulihkan pendaftar berstatus approved tanpa NIM.
- **Plan:** Mengimplementasikan atomic native UPSERT sebelum pemanggilan row lock, menata ulang urutan penguncian dan meminimalkan durasi tahan lock, menambahkan kemampuan self-healing data pada idempotensi, menyediakan opsi `auto_commit` untuk composability unit of work, serta menambahkan unit test pembuktian.
- **Act:** Memodifikasi `app/services/pmb.py`, memperluas `tests/test_state_machine.py`, memvalidasi seluruh 46 unit test lolos tanpa error, mendokumentasikan analisis perbaikan pada Bagian 9 dokumen Minggu 4, serta menyusun catatan log transparansi AI.
- **Reflect:** Menghadapi beban kerja multi-worker dengan konkurensi tinggi membutuhkan pemahaman mendalam tentang semantik locking mesin basis data relasional (perbedaan Gap Lock vs Record Lock di InnoDB). Arsitektur yang tangguh mengombinasikan pencegahan di level SQL (atomic upsert) dan pertahanan di level aplikasi (self-healing idempotency & resilient retry loops).

---

### Prompt #7 (versi: V7 - Peningkatan Test Coverage 99%, Audit Best Practices, & Eliminasi Asersi Lemah)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Meningkatkan cakupan pengujian (*test coverage*) modul PMB mendekati 100% menggunakan `pytest --cov=app --cov-branch --cov-report=term-missing`, menguji seluruh cabang kritis yang belum tersentuh (retry exhaustion, kuota 9999, race condition safety net, validasi batas usia, dialek MySQL, batas transaksi `auto_commit=False`), serta memperketat seluruh asersi lemah (*weak assertions*) sesuai *best practice* rekayasa perangkat lunak.
- **Prompt:**
  ```text
  Coba kamu test menggunakan `pytest --cov=app --cov-report=term-missing`.

  Untuk setiap baris atau cabang yang belum tersentuh, tentukan apakah itu
  cabang penting (error handling, 400/404/409, batas 9999, retry) dan usulkan
  tes tambahan. Peringatkan juga bagian yang coverage-nya tinggi tetapi
  assert-nya lemah.

  [Dilanjutkan instruksi pengguna:]
  oke coba kamu perbaiki untuk coverage (terapkan bestpractice), kemudian kamu commit dan tambahkan di ai-usage-log
  ```
- **Output ringkas:**
  1. Penambahan berkas uji baru [tests/test_coverage_edge_cases.py](file:///home/zainun/git/istn/sevima-mini/tests/test_coverage_edge_cases.py) dengan 22 skenario pengujian komprehensif:
     - `test_database_get_db_lifecycle`: Memverifikasi siklus generator `get_db()` dan penutupan sesi pada blok `finally`.
     - `test_seed_data_execution_and_idempotency` & `test_seed_data_initial_insert_and_exception`: Menguji skrip seeding master data, pemanggilan `db.add`, `db.commit`, penanganan exception, dan `db.rollback`.
     - `test_root_endpoint_health_check` & `test_custom_openapi_schema_caching_and_removal_of_422`: Menguji endpoint root serta penghapusan respons 422 pada skema OpenAPI (ADR-003) dan mekanisme *schema caching*.
     - `test_models_repr`: Menguji representasi string `__repr__` untuk seluruh model data PMB.
     - `test_schema_phone_sanitizer_non_string` & `test_schema_age_validation_boundaries`: Menguji batas usia < 14 tahun (400), usia > 80 tahun (400), dan nilai null pada tanggal lahir.
     - `test_generate_nim_mysql_dialect` & `test_generate_nim_other_dialect`: Menguji eksekusi atomic UPSERT pada dialek MySQL InnoDB dan fallback nested transaction pada dialek lain.
     - `test_register_commit_race_condition_*`: Menguji penanganan `IntegrityError` saat commit registrasi untuk unique email (409), foreign key (400), check constraint (400), dan fallback (409).
     - `test_approve_retry_exhaustion_raises_409`: Menguji kegagalan retry 3 kali melempar HTTP 409 Conflict dan melakukan rollback 3 kali.
     - `test_approve_quota_9999_exceeded_via_endpoint`: Menguji penolakan approval HTTP 400 saat kuota 9999 terlampaui.
     - `test_approve_calon_orphan_prodi_raises_400`: Menguji pelemparan HTTP 400 saat relasi prodi calon mahasiswa tidak ditemukan.
     - `test_approve_and_reject_with_auto_commit_false`: Menguji composability transaksi unit-of-work di mana hanya `db.flush()` yang dipanggil tanpa `db.commit()`.
  2. Perbaikan dan penguatan asersi lemah pada pengujian eksisting:
     - [tests/test_nim_counter.py](file:///home/zainun/git/istn/sevima-mini/tests/test_nim_counter.py): Menambahkan spy verifikasi `db.rollback` pada uji retry dan memperluas verifikasi body respons pada `test_09`.
     - [tests/test_state_machine.py](file:///home/zainun/git/istn/sevima-mini/tests/test_state_machine.py): Menambahkan asersi detail pesan error pada pengujian 404.
     - [tests/test_pmb_pytest.py](file:///home/zainun/git/istn/sevima-mini/tests/test_pmb_pytest.py): Memperketat asersi validasi format nomor HP agar spesifik memeriksa field `phone`, serta memverifikasi invarian database counter `last_number` tidak bertambah pada operasi idempotent.
  3. Konfigurasi [.gitignore](file:///home/zainun/git/istn/sevima-mini/.gitignore) untuk mengabaikan artefak `.coverage` dan `.pytest_cache/`.
  4. Hasil akhir: **Test coverage melonjak menjadi 99%** (366/367 statements ter-cover), dengan seluruh **68 tes pytest** dan **39 tes unittest** lolos 100%.
  5. Pembaruan dokumentasi di [perbaikan/minggu-04/README.md](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-04/README.md).
- **Keputusan Arsitektur Utama:**
  1. **Strict & Specific Assertions:** Mengganti asersi status code tunggal (*status-only checks*) dan substring pencocokan longgar dengan verifikasi struktur body, pesan error spesifik per-field, dan efek samping database riil (*database state invariance*).
  2. **Comprehensive Concurrency Safety Net Coverage:** Menguji seluruh kemungkinan rute benturan basis data (unique conflict, foreign key error, retry exhaustion) melalui simulasi *flaky/mocked transactions* sehingga perilakunya di produksi terbukti deterministik.
- **Commit terkait:** `24c2871` - `test(pmb): boost test coverage to 99% with edge cases, strong assertions, and best practices [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Analisis coverage awal menunjukkan angka 79% (75% branch) di mana cabang-cabang penanganan error penting (seperti retry exhaustion 409, kuota 9999 pada service level, batas usia pendaftaran, dan kegagalan commit akibat race condition) belum teruji. Selain itu, ditemukan asersi lemah pada beberapa pengujian yang hanya memeriksa kode status 200/404 tanpa memvalidasi integritas data respons.
- **Plan:** Menyusun rencana pengujian menyeluruh yang mencakup kasus batas (*edge cases*), simulasi dialek MySQL produksi, verifikasi transaksi unit-of-work, serta memperkuat asersi pengujian eksisting dengan spy rollback dan verifikasi invarian tabel database.
- **Act:** Mengimplementasikan 22 tes baru di `tests/test_coverage_edge_cases.py`, memperketat asersi di `test_nim_counter.py`, `test_state_machine.py`, dan `test_pmb_pytest.py`, menjalankan analisis coverage (mencapai 99%), dan mendokumentasikan hasilnya.
- **Reflect:** Angka coverage tinggi semata tidak menjamin kualitas tanpa asersi yang kuat. Mengombinasikan cakupan cabang yang tinggi (99%) dengan asersi yang presisi (*asserting state, behavior, and side-effects*) adalah standar emas pengujian perangkat lunak profesional untuk menjamin stabilitas sistem di lingkungan produksi.

---

### Prompt #8 (versi: V8 - Dokumentasi OpenAPI Komprehensif pada Router PMB)
- **Tanggal / alat AI:** 14 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:** Menambahkan dokumentasi OpenAPI standar enterprise pada router PMB: pengelompokan endpoint via `tags`, penulisan `summary` dan narasi Markdown `description` tiap endpoint, serta pendokumentasian status kode error HTTP 400, 404, dan 409 pada parameter `responses` lengkap dengan skenario contoh pesan error JSON riil, tanpa mengubah logika implementasi endpoint.
- **Prompt:**
  ```text
  Tambahkan dokumentasi OpenAPI pada router PMB: tags agar endpoint
  terkelompok, summary dan description tiap endpoint, serta parameter
  responses untuk mendokumentasikan 400, 404, dan 409 dengan contoh
  isi pesan error. Jangan mengubah logika endpoint.

  [Dilanjutkan instruksi pengguna:]
  sekarang kamu commit dan save ai-usage-log
  ```
- **Output ringkas:**
  1. Pembaruan controller router pada [app/routers/pmb.py](file:///home/zainun/git/istn/sevima-mini/app/routers/pmb.py):
     - Penyematan tag deklaratif `tags=["Penerimaan Mahasiswa Baru (PMB)"]` pada router untuk mengelompokkan seluruh operasi PMB di Swagger UI dan ReDoc.
     - Penambahan `summary` dan `description` mendalam berbasis Markdown untuk 5 rute PMB: `POST /register`, `PUT /approve/{id}`, `PUT /reject/{id}`, `GET /status/{id}`, dan `GET /stats`.
     - Dokumentasi lengkap parameter `responses` mencakup respons sukses (201/200) serta status kegagalan HTTP 400 (validation error, foreign key error, invalid prodi code, kuota 9999 penuh), HTTP 404 (calon mahasiswa tidak ditemukan), dan HTTP 409 (email duplikat, transisi terminal rejected/approved, dan benturan integritas data) beserta contoh payload JSON konkret.
     - Logika internal seluruh endpoint tetap dipertahankan murni (*thin controller* mendelegasikan ke `PMBService`).
  2. Pembaruan dokumentasi teknis di [perbaikan/minggu-04/README.md](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-04/README.md) (*Bagian 11: Standarisasi Dokumentasi OpenAPI & Integrasi Swagger UI*).
  3. Verifikasi pengujian otomatis: Seluruh **68 tes pytest** dan **39 tes unittest** tetap lolos 100% dengan **coverage 99%**.
- **Keputusan Arsitektur Utama:**
  - **Self-Documenting API & Developer Experience (DX):** Dokumentasi yang kaya langsung di level router memberikan kejelasan kontrak API bagi frontend developer, QA engineer, dan sistem pihak ketiga tanpa perlu membuka kode sumber service. Menyediakan contoh JSON riil untuk seluruh variasi error (400, 404, 409) mempercepat integrasi dan proses penanganan error di sisi klien.
- **Commit terkait:** `c010b0c` - `docs(pmb): add comprehensive OpenAPI documentation with tags, descriptions, and error responses [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Endpoint PMB sebelumnya telah memiliki dokumentasi dasar namun belum mencakup deskripsi komprehensif aturan bisnis, pengelompokan tag terpadu di Swagger UI, serta contoh payload error 400/404/409 yang detail.
- **Plan:** Memperkaya metadata dekorator FastAPI pada `app/routers/pmb.py` dengan `tags`, `summary`, `description` Markdown, dan kamus `responses` berstruktur `content.application.json.examples`, sembari menjaga logika endpoint tetap tidak tersentuh.
- **Act:** Mengedit `app/routers/pmb.py`, memverifikasi skema JSON OpenAPI via `app.openapi()`, memastikan seluruh 68 unit test lolos tanpa regresi, memperbarui dokumentasi Minggu 4, serta mencatat entri log AI.
- **Reflect:** Dokumentasi OpenAPI yang lengkap dan tersinkronisasi langsung dengan kode (*living documentation*) menjamin transparansi arsitektur API dan memudahkan kolaborasi lintas tim rekayasa perangkat lunak.

---

### Prompt #9 (versi: V9 - Skrip Uji Konkurensi Paralel, Konfigurasi Dinamis .env, Penerbitan ADR-004 PDF, dan Verifikasi Empiris)
- **Tanggal / alat AI:** 15 November 2026 / Gemini (Gemini 3.8 Flash)
- **Tujuan:**
  1. Membuat skrip pengujian manual konkurensi paralel [scripts/test_concurrent_approval.py](file:///home/zainun/git/istn/sevima-mini/scripts/test_concurrent_approval.py) menggunakan `requests`, `threading`, dan `threading.Barrier` untuk menguji $N$ pasang request persetujuan simultan, membuktikan ketiadaan NIM ganda (*zero duplicate NIM*) dan keteraturan urutan tanpa celah (*gapless sequence*).
  2. Menyempurnakan konfigurasi koneksi basis data pada [app/database.py](file:///home/zainun/git/istn/sevima-mini/app/database.py) dan [app/alembic/env.py](file:///home/zainun/git/istn/sevima-mini/app/alembic/env.py) agar dinamis membaca berkas `.env` via `python-dotenv`, mendukung koneksi MySQL di produksi (`pymysql`, `cryptography`) dan SQLite di pengujian, dengan parameter driver yang aman (`check_same_thread` dan `PRAGMA foreign_keys` hanya diaktifkan jika dialek SQLite).
  3. Mengorganisasi seluruh tangkapan layar bukti eksekusi dari `SS/` ke [perbaikan/minggu-04/](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-04/) dengan penamaan berkas standar yang deskriptif (bukti skrip uji konkurensi, migrasi Alembic, eksekusi unittest, dan Swagger UI).
  4. Menerbitkan dokumen Architecture Decision Record resmi [documents/ADR-004.pdf](file:///home/zainun/git/istn/sevima-mini/documents/ADR-004.pdf) setebal 6 halaman standar A4 menggunakan engine LibreOffice headless.
  5. Menyelaraskan katalog dan tautan di [README.md](file:///home/zainun/git/istn/sevima-mini/README.md), [perbaikan/README.md](file:///home/zainun/git/istn/sevima-mini/perbaikan/README.md), dan [perbaikan/minggu-04/README.md](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-04/README.md).
- **Output ringkas:**
  1. Berkas skrip konkurensi mandiri [scripts/test_concurrent_approval.py](file:///home/zainun/git/istn/sevima-mini/scripts/test_concurrent_approval.py) lengkap dengan verifikasi asersi keunikan dan sekuensial.
  2. Templat konfigurasi lingkungan [.env.example](file:///home/zainun/git/istn/sevima-mini/.env.example) serta proteksi keamanan [.gitignore](file:///home/zainun/git/istn/sevima-mini/.gitignore) untuk `.env` dan `.env.local`.
  3. Dokumen resmi [documents/ADR-004.pdf](file:///home/zainun/git/istn/sevima-mini/documents/ADR-004.pdf) dengan 7 bagian komprehensif (Konteks, 4 Alternatif Desain, Keputusan Transaksi & State Machine, Konsekuensi, 9 Pola Desain Terapan, Transparansi AI & Bukti Empiris, serta Referensi).
  4. Penyusunan 13 tangkapan layar bukti pengujian di [perbaikan/minggu-04/](file:///home/zainun/git/istn/sevima-mini/perbaikan/minggu-04/) yang terintegrasi di dokumen laporan.
  5. Verifikasi pengujian otomatis: Seluruh **68 tes pytest** dan **39 tes unittest** lolos 100% dengan cakupan kode **99%**.
- **Keputusan Arsitektur Utama:**
  1. **Empirical Concurrency Verification:** Menegaskan bahwa pengujian konkurensi tidak cukup hanya mengandalkan unit test mock, melainkan wajib diverifikasi secara empiris melalui *stress test* paralel multi-thread/multi-worker di lingkungan jaringan HTTP riil.
  2. **Multi-Dialect Compatibility by Environment:** Mengadopsi prinsip *Twelve-Factor App* (Konfigurasi di Environment) untuk memisahkan konfigurasi database lokal SQLite dan produksi MySQL tanpa mengubah kode inti aplikasi.
- **Commit terkait:** `c1d31af` - `docs(adr): create ADR-004 PDF and finalize week 4 concurrency test documentation`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Setelah implementasi row lock dan state machine selesai, diperlukan bukti empiris bahwa request simultan dari banyak worker tidak menghasilkan NIM kembar atau celah nomor urut loncat. Selain itu, diperlukan dukungan konfigurasi `.env` yang fleksibel untuk migrasi ke MySQL, pengorganisasian bukti visual, dan penerbitan dokumen formal ADR-004 format PDF.
- **Plan:** Membangun skrip uji konkurensi paralel berbasis `threading.Barrier`, memperbarui `database.py` dan `env.py` agar agnostik dialek, menata tangkapan layar di `perbaikan/minggu-04/`, menghasilkan PDF ADR-004 via LibreOffice headless, dan memperbarui seluruh referensi dokumen.
- **Act:** Menulis skrip uji dan memverifikasi output 10 request (100% unik & gapless), memasang `python-dotenv`, merender dokumen ADR-004 (6 halaman A4 rapi tanpa teks terpotong), memperbarui tabel bukti di `perbaikan/minggu-04/README.md`, dan memastikan status tes tetap hijau.
- **Reflect:** Kombinasi antara pembuktian empiris berbasis skrip konkurensi dan dokumentasi keputusan arsitektur (ADR) berstandar PDF menyajikan transparansi teknis tingkat tinggi yang membuktikan kesiapan modul PMB untuk lingkungan produksi skala enterprise.

---

## AI Usage Log: Minggu 5

### Prompt #1 (versi: V1 - Model SQLAlchemy 2.0 Modul KRS, Migrasi Alembic & Seeding Awal)
- **Tanggal / alat AI:** 20 Desember 2026 / Antigravity (Gemini)
- **Tujuan:** Melanjutkan basis kode FastAPI "SEVIMA Mini" ke modul KRS dengan membuat model SQLAlchemy 2.0 (`mata_kuliah`, `prerequisite` sebagai `Table`, `krs`, `krs_detail`, `skala_nilai`), relasi self-referencing `MataKuliah.prasyarat` dengan `primaryjoin`/`secondaryjoin` eksplisit, migrasi Alembic (`down_revision = '20261114_0002'`), serta pembaruan `app/seed.py` yang idempoten.
- **Prompt:**
  ```text
  Anda adalah backend engineer Python senior.

  Konteks:
  Melanjutkan proyek FastAPI "SEVIMA Mini" yang sudah ada dari modul PMB (BUKAN membuat proyek baru).
  Stack: Python 3, FastAPI, SQLAlchemy 2.0 (Mapped, mapped_column, DeclarativeBase dari app/database.py — BUKAN gaya lama), Alembic (revisi terakhir: '20261114_0002' di app/alembic/versions/), SQLite (dev, PRAGMA foreign_keys=ON sudah aktif) dan MySQL (produksi).
  Referensi modul PMB yang sudah ada: tabel `calon_mahasiswa` memiliki kolom `nim` (String(20), UNIQUE, nullable=True).

  Tugas:
  1. Buat model SQLAlchemy 2.0 di `app/models/krs.py` dan ekspor di `app/models/__init__.py` untuk tabel berikut:
     - `mata_kuliah`, `prerequisite` (Table object), `krs` (Enum KRSStatus, UNIQUE (nim, semester)), `krs_detail` (UNIQUE (krs_id, kode_mk), cascade="all, delete-orphan"), `skala_nilai`.
  2. Pada `MataKuliah`, definisikan relationship self-referencing `prasyarat` dengan `primaryjoin` dan `secondaryjoin` EKSPLISIT (lambda) beserta penjelasan arah kedua join.
  3. Buat migrasi Alembic baru (`down_revision = '20261114_0002'`) lengkap dengan `upgrade()` dan `downgrade()` (urutan drop memperhatikan FK) serta `PRAGMA foreign_keys = ON` untuk SQLite.
  4. Perbarui `app/seed.py` untuk mengisi data awal `skala_nilai` (A=4..E=0) dan data dummy mata kuliah + prasyarat.

  [Dilanjutkan instruksi pengguna:]
  coba kamu test alembic dan python app/seed.py
  ```
- **Output ringkas:**
  1. Model SQLAlchemy 2.0 pada [app/models/krs.py](file:///home/zainun/git/istn/sevima-mini/app/models/krs.py) dan ekspor pada [app/models/__init__.py](file:///home/zainun/git/istn/sevima-mini/app/models/__init__.py):
     - `MataKuliah` dengan CHECK constraint `sks BETWEEN 1 AND 4`, `hari BETWEEN 1 AND 6`, `jam_mulai < jam_selesai`, serta relasi self-referencing `prasyarat` (`primaryjoin`: `MataKuliah.kode_mk == prerequisite.c.kode_mk`, `secondaryjoin`: `MataKuliah.kode_mk == prerequisite.c.kode_prasyarat`) dan relasi balik `dibutuhkan_oleh`.
     - `prerequisite` sebagai SQLAlchemy `Table` object (PK gabungan `(kode_mk, kode_prasyarat)`, FK ke `mata_kuliah.kode_mk`, dan CHECK `kode_mk <> kode_prasyarat`).
     - `KRS` dengan FK `nim -> calon_mahasiswa.nim`, Enum `KRSStatus` (`draft`, `submitted`, `approved`, `revision`; default `draft`) dengan CHECK constraint `ck_krs_status`, UNIQUE `(nim, semester)`, dan relasi `details` memakai `cascade="all, delete-orphan"`.
     - `KRSDetail` dengan FK `krs_id -> krs.id` (`ON DELETE CASCADE`), FK `kode_mk -> mata_kuliah.kode_mk` (`ON DELETE RESTRICT`), `nilai` nullable, dan UNIQUE `(krs_id, kode_mk)`.
     - `SkalaNilai` dengan PK `huruf` dan CHECK `bobot BETWEEN 0 AND 4`.
  2. Migrasi Alembic baru pada [app/alembic/versions/20261220_0003_create_krs_tables.py](file:///home/zainun/git/istn/sevima-mini/app/alembic/versions/20261220_0003_create_krs_tables.py) (`down_revision = '20261114_0002'`) dengan `PRAGMA foreign_keys = ON;` untuk SQLite pada `upgrade()` dan `downgrade()` serta urutan drop aman FK (`krs_detail` → `krs` → `prerequisite` → `skala_nilai` → `mata_kuliah`).
  3. Pembaruan [app/seed.py](file:///home/zainun/git/istn/sevima-mini/app/seed.py) secara idempoten untuk `skala_nilai` (A=4..E=0) dan 6 mata kuliah dummy (`Algoritma`, `Struktur Data` butuh `Algoritma`, `Kalkulus 1`, `Kalkulus 2` butuh `Kalkulus 1`, `Basis Data`, `Statistika`).
  4. Verifikasi empiris menggunakan SQLAlchemy `2.0.59` dan Alembic `1.20.1` pada salinan database: siklus `upgrade head` → `downgrade -1` → `upgrade head`, idempotensi `seed_data()` (2x eksekusi), arah relasi `prasyarat`, serta `cascade="all, delete-orphan"` seluruhnya lolos. Ditemukan paket `python3-dotenv` belum terpasang di Python sistem saat memanggil CLI `alembic` langsung.
- **Keputusan Arsitektur Utama:**
  1. **Cross-Dialect Enum + Explicit CHECK Constraint:** Menggunakan `SAEnum(..., native_enum=False, create_constraint=False)` dipadukan dengan `CheckConstraint` bernama `ck_krs_status` agar tipe objek di ORM tetap berupa `KRSStatus` sekaligus menghasilkan DDL portabel untuk SQLite dan MySQL 8.0+.
  2. **FK-Safe Downgrade untuk MySQL InnoDB & SQLite:** Menggunakan `op.drop_table(...)` berurutan dari child ke parent tanpa `op.drop_index()` terpisah pada kolom FK, mencegah error MySQL `ERROR 1553 (Cannot drop index needed in a foreign key constraint)`.
- **Commit terkait:** `45b7aa0` - `feat(krs): add KRS SQLAlchemy 2.0 models, Alembic migration, and seed data [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Modul KRS memerlukan integrasi langsung ke kolom unik `calon_mahasiswa.nim` dari modul PMB yang sudah ada, serta pemodelan graf prasyarat *self-referencing* yang sangat rawan terbalik arah join-nya jika tidak eksplisit.
- **Plan:** Memodelkan seluruh 5 tabel KRS memakai SQLAlchemy 2.0 `Mapped`/`mapped_column`, mendokumentasikan semantik `primaryjoin` dan `secondaryjoin` pada `MataKuliah.prasyarat`, menyiapkan migrasi Alembic berantai dari `20261114_0002`, dan menguji penuh siklus migrasi + seeding.
- **Act:** Membuat `app/models/krs.py`, memperbarui `app/models/__init__.py`, membuat migrasi `20261220_0003_create_krs_tables.py`, memperbarui `app/seed.py`, serta memverifikasi siklus upgrade/downgrade dan relasi ORM dengan SQLAlchemy 2.0 & Alembic.
- **Reflect:** Pengujian langsung terhadap siklus `upgrade → seed → downgrade` saat `PRAGMA foreign_keys = ON` efektif mendeteksi potensi pelanggaran urutan drop tabel maupun ketidakcocokan arah relasi sejak awal sebelum layanan bisnis dibangun.

---

### Prompt #2 (versi: V2 - Query Cek Prasyarat `NOT EXISTS`, Analisis Indeks & Panduan `EXPLAIN` MySQL)
- **Tanggal / alat AI:** 20 Desember 2026 / Antigravity (Gemini)
- **Tujuan:** Membangun fungsi query tunggal bebas N+1 `prasyarat_belum_lulus()` berbasis SQLAlchemy 2.0 (`NOT EXISTS`) beserta padanan raw SQL di `app/services/krs_queries.py`, menganalisis cakupan indeks PK/UNIQUE dan usulan covering index, serta menyediakan perintah `EXPLAIN` MySQL (sebelum/sesudah indeks) dan panduan pembacaan kolom `type`.
- **Prompt:**
  ```text
  Konteks:
  Melanjutkan model KRS SEVIMA Mini di `app/models/krs.py` (`mata_kuliah`, `prerequisite`, `krs`, `krs_detail`, `skala_nilai`) dengan SQLAlchemy 2.0 dan MySQL/SQLite.

  Tugas:
  1. Buat modul `app/services/krs_queries.py` berisi fungsi `prasyarat_belum_lulus(db: Session, nim: str, semester_aktif: str, kode_mk: str) -> list[str]` (SQLAlchemy 2.0) beserta padanan raw SQL-nya (pola `NOT EXISTS`, `krs.semester < :semester_aktif`, `skala_nilai.bobot >= 2`).
  2. Batasan wajib: perbandingan via `skala_nilai.bobot` (bukan string `nilai >= 'C'`), `nilai IS NULL` tidak dianggap lulus, tanpa query di dalam loop (hindari N+1).
  3. Analisis indeks: kolom di `WHERE`/`JOIN`, indeks otomatis PK/UNIQUE, dan usulan indeks tambahan (`=` didahulukan, rentang seperti `semester` belakangan).
  4. Perintah SQL `EXPLAIN` MySQL sebelum dan sesudah indeks, serta cara membaca kolom `type` (`ALL` vs `ref`/`eq_ref`) untuk dokumentasi.

  [Dilanjutkan instruksi pengguna:]
  Minta tolong tadi hasil ini saya mau kamu commit, kemudian tambahkan pada logs/ai-usage-log.md
  ```
- **Output ringkas:**
  1. Modul baru [app/services/krs_queries.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_queries.py) dan ekspor pada [app/services/__init__.py](file:///home/zainun/git/istn/sevima-mini/app/services/__init__.py):
     - `prasyarat_belum_lulus(db, nim, semester_aktif, kode_mk) -> list[str]` memakai `select()` + `~exists(...)` terkorrelasi ke `prerequisite`, `INNER JOIN skala_nilai` dengan `skala_nilai.bobot >= 2`, `KRSDetail.nilai.is_not(None)`, dan `KRS.semester < semester_aktif`.
     - Konstanta `PRASYARAT_BELUM_LULUS_SQL` dan helper `prasyarat_belum_lulus_raw()` sebagai padanan raw SQL yang setara 100%.
  2. Verifikasi 8 skenario batas (belum ambil, tanpa prasyarat, nilai `D` & `NULL`, isolasi antar `nim`, pengambilan di semester aktif, mengulang MK hingga lulus `C`, dan perubahan semester aktif) dengan pembuktian `len(query_log) == 1` (single query, bebas N+1) serta pemeriksaan `EXPLAIN QUERY PLAN`.
  3. Analisis indeks komprehensif: mengonfirmasi `pk_prerequisite (kode_mk, kode_prasyarat)`, `pk_mata_kuliah (kode_mk)`, `uq_krs_nim_semester (nim, semester)` (equality `nim` di depan, range `semester` di belakang), `uq_krs_detail_krs_mk (krs_id, kode_mk)`, dan `pk_skala_nilai (huruf)` sudah otomatis terindeks, serta mengusulkan covering index `ix_krs_detail_krs_mk_nilai ON krs_detail (krs_id, kode_mk, nilai)` untuk mengeliminasi *table lookup* saat membaca `nilai`.
  4. Dokumentasi perintah `EXPLAIN` & `EXPLAIN ANALYZE` MySQL sebelum/sesudah indeks beserta panduan membaca kolom `type` (`const`, `eq_ref`, `ref`, `range`, `index`, `ALL`), `key`, `rows`, dan `Extra` (`Using index`, `Not exists`/`FirstMatch`).
- **Keputusan Arsitektur Utama:**
  1. **Correlated `NOT EXISTS` Single-Query Pattern:** Menghindari pola N+1 loop maupun perbandingan string huruf nilai yang salah secara leksikografis (`'A' < 'C'`), serta secara alami menangani kasus mahasiswa mengulang mata kuliah (*retake*) karena cukup 1 riwayat lulus (`bobot >= 2`) sebelum `semester_aktif`.
  2. **Index-First Query Design (Equality-Before-Range & Covering Index):** Memanfaatkan indeks komposit `(nim, semester)` yang sesuai aturan *leftmost prefix* B-Tree (`=` dulu baru `<`), serta melengkapinya dengan usulan covering index `(krs_id, kode_mk, nilai)` pada `krs_detail`.
- **Commit terkait:** `f8d52bf` - `feat(krs): add single-query NOT EXISTS prerequisite check in krs_queries [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Pemeriksaan prasyarat KRS sering jatuh pada tiga jebakan klasik: query N+1 di dalam loop mata kuliah, perbandingan string `nilai >= 'C'` yang salah secara alfabetis, dan kegagalan mengabaikan nilai `NULL` pada mata kuliah yang sedang berjalan.
- **Plan:** Merancang satu query SQLAlchemy 2.0 berbasis `NOT EXISTS` dengan join `skala_nilai.bobot >= 2` dan filter `nilai IS NOT NULL` + `krs.semester < semester_aktif`, lalu memverifikasi rencana eksekusi (`EXPLAIN QUERY PLAN`) serta menyusun panduan `EXPLAIN` MySQL.
- **Act:** Mengimplementasikan `app/services/krs_queries.py`, mengekspornya di `app/services/__init__.py`, menjalankan pengujian seluruh skenario batas dengan penghitung query (`query_count == 1`), dan melakukan commit perubahan beserta pencatatan log AI.
- **Reflect:** Memeriksa langsung `EXPLAIN QUERY PLAN` membantu melihat secara objektif perbedaan antara indeks biasa (`USING INDEX` pada `krs_detail`) dan covering index (`USING COVERING INDEX` pada `krs`), sehingga usulan indeks tambahan didasarkan pada bukti eksekusi nyata, bukan sekadar asumsi.

---

### Prompt #3 (versi: V3 - Implementasi Chain of Responsibility Validator KRS & Unit Test)
- **Tanggal / alat AI:** 20 Desember 2026 / Antigravity (Gemini)
- **Tujuan:** Mengimplementasikan pola *Chain of Responsibility* (+ *Template Method*) pada [app/services/krs_validators.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_validators.py) untuk validasi penambahan mata kuliah ke KRS secara *fail-fast*, bebas N+1 query, dan tanpa dependency ke FastAPI/HTTP, dilengkapi unit test komprehensif di [tests/test_krs_validators.py](file:///home/zainun/git/istn/sevima-mini/tests/test_krs_validators.py).
- **Prompt:**
  ```text
  Anda adalah arsitek OOP senior.

  Konteks:
  Melanjutkan proyek SEVIMA Mini (Python 3, SQLAlchemy 2.0) dengan model di `app/models/krs.py` dan fungsi `prasyarat_belum_lulus` di `app/services/krs_queries.py`.

  Tugas:
  Implementasikan pola Chain of Responsibility di `app/services/krs_validators.py` untuk validasi penambahan mata kuliah ke KRS:
  1. `ValidationResult`: `@dataclass(frozen=True)` dengan atribut `ok: bool` dan `message: str = ""`.
  2. `KRSContext`: `@dataclass` berisi `nim: str`, `semester: str`, `existing: list[MataKuliah]` (mata kuliah yang sudah ada di KRS), `new_course: MataKuliah`, dan `db: Session`.
  3. `Validator(ABC)`:
     - `set_next(nxt: Validator) -> Validator` (menyimpan validator berikutnya dan mengembalikannya agar bisa dirangkai).
     - `validate(ctx: KRSContext) -> ValidationResult` (mesin rantai / Template Method: memanggil `_check(ctx)`; jika gagal atau `_next is None`, langsung kembalikan hasil; jika lolos, teruskan ke `_next.validate(ctx)`).
     - `_check(ctx: KRSContext) -> ValidationResult` sebagai `@abstractmethod`.
  4. Konstanta tunggal `MAX_SKS = 24` (tidak boleh ada angka 24 berserakan di luar konstanta).
  5. Empat validator konkret:
     - `DuplicateValidator`: cek apakah `new_course.kode_mk` sudah ada di `existing`. Pesan menyebut nama/kode MK ("Mata kuliah ... sudah ada di KRS").
     - `SKSValidator`: jumlahkan SKS `existing` + `new_course.sks`; tepat 24 SKS MASIH diizinkan; jika > 24 tolak dengan pesan menyebut angka (contoh: "Total SKS 27 melebihi batas 24").
     - `PrerequisiteValidator`: panggil `prasyarat_belum_lulus`; jika ada yang belum lulus, tolak dengan pesan menyebut nama mata kuliah prasyaratnya (contoh: "Prasyarat tidak terpenuhi: Algoritma").
     - `ConflictValidator`: cek bentrok jadwal dengan rumus irisan interval: `hari sama AND mulai_1 < selesai_2 AND mulai_2 < selesai_1` (jadwal bersambung mis. selesai 11.30 & mulai 11.30 TIDAK bentrok). Pesan menyebut kedua nama mata kuliah yang bertabrakan beserta harinya.
  6. Fungsi `build_chain(validators: list[Validator]) -> Validator` dan `create_default_krs_validators() -> list[Validator]` dengan urutan:
     `DuplicateValidator -> SKSValidator -> PrerequisiteValidator -> ConflictValidator` (berikan komentar alasan urutan ini).

  Batasan:
  - Rantai berhenti di kegagalan pertama (fail-fast).
  - Tidak ada query di dalam perulangan (hindari N+1).
  - Tidak ada dependency ke FastAPI/HTTP di modul ini.

  Format output: kode lengkap `app/services/krs_validators.py`, lalu ringkasan singkat urutan validasi.
  ```
- **Output ringkas:**
  1. Implementasi pola *Chain of Responsibility* + *Template Method* pada [app/services/krs_validators.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_validators.py):
     - `ValidationResult` (`@dataclass(frozen=True)`), `KRSContext` (`@dataclass`), `Validator(ABC)` dengan `set_next`, `validate`, dan `@abstractmethod _check`, serta konstanta tunggal `MAX_SKS = 24`.
     - Empat validator konkret: `DuplicateValidator`, `SKSValidator`, `PrerequisiteValidator`, dan `ConflictValidator` (irisan interval ketat `<` sehingga jadwal bersambung `11:30`–`11:30` tidak bentrok).
     - `build_chain()` dan `create_default_krs_validators()` dengan urutan `DuplicateValidator -> SKSValidator -> PrerequisiteValidator -> ConflictValidator`.
  2. Pembaruan [app/services/__init__.py](file:///home/zainun/git/istn/sevima-mini/app/services/__init__.py) menggunakan PEP 562 lazy `__getattr__` untuk ekspor modul `pmb`, sehingga import `app.services.krs_validators` benar-benar bebas dari dependency transitif FastAPI/HTTP.
  3. Penambahan 19 unit test pada [tests/test_krs_validators.py](file:///home/zainun/git/istn/sevima-mini/tests/test_krs_validators.py) (seluruh 19/19 tes lolos): memverifikasi immutability (`FrozenInstanceError`), abstraksi `Validator()` (`TypeError`), batas tepat `MAX_SKS = 24`, jadwal bersambung, fail-fast dengan 0 query DB pada kegagalan `Duplicate`/`SKS`, dan tepat 1 query DB pada `PrerequisiteValidator`.
- **Keputusan Arsitektur Utama:**
  1. **Fail-Fast Ordered Chain:** Pemeriksaan in-memory termurah (`DuplicateValidator`, `SKSValidator`) diletakkan sebelum pemeriksaan database (`PrerequisiteValidator`) agar request invalid ditolak dengan 0 query DB, lalu diakhiri `ConflictValidator` agar pelanggaran syarat akademik dilaporkan sebelum konflik slot jadwal.
  2. **Pure Domain Isolation (PEP 562 Lazy Package Export):** Memisahkan domain validator sepenuhnya dari framework HTTP (FastAPI) sehingga mudah diuji secara terisolasi dan dapat digunakan ulang dari CLI/worker/service lain.
- **Commit terkait:** `b3ed7bf` - `feat(krs): implement Chain of Responsibility KRS validators and unit tests [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Validasi KRS melibatkan beberapa aturan independen dengan biaya eksekusi berbeda (in-memory vs query database), sehingga memerlukan arsitektur modular yang mudah diperluas tanpa menumpuk percabangan `if-else` di satu fungsi monolitik.
- **Plan:** Memodelkan setiap aturan sebagai handler `Validator(ABC)` tersendiri dalam pola *Chain of Responsibility* yang dirangkai via `build_chain()`, serta memverifikasi perilaku *fail-fast*, immutability `ValidationResult`, dan jumlah query SQL menggunakan unit test terisolasi.
- **Act:** Mengimplementasikan `app/services/krs_validators.py`, menyempurnakan lazy export di `app/services/__init__.py`, menulis dan menjalankan 19 unit test di `tests/test_krs_validators.py` (100% lulus), serta memverifikasi langsung perilaku `FrozenInstanceError` dan `TypeError` untuk kelas abstrak.
- **Reflect:** Pengujian eksplisit terhadap jumlah query SQL (`before_cursor_execute`) dan kontrak OOP (`frozen=True`, `ABC`) memastikan pola desain tidak hanya rapi di atas kertas, tetapi juga benar-benar bebas N+1 dan tahan terhadap mutasi tak disengaja di runtime.

---

### Prompt #4 (versi: V4 - Suite Pytest Parametrik AAA untuk Validator KRS & Lazy Import FastAPI di `conftest.py`)
- **Tanggal / alat AI:** 20 Desember 2026 / Antigravity (Gemini)
- **Tujuan:** Menyusun suite pengujian berbasis `pytest` (pola AAA, `@pytest.mark.parametrize`, data dummy mahasiswa Budi & katalog mata kuliah contoh) di [tests/test_krs_validators.py](file:///home/zainun/git/istn/sevima-mini/tests/test_krs_validators.py) yang mencakup seluruh kasus batas `ConflictValidator`, `SKSValidator`, `DuplicateValidator`, dan `PrerequisiteValidator`, serta memisahkan import FastAPI pada [tests/conftest.py](file:///home/zainun/git/istn/sevima-mini/tests/conftest.py) agar tes domain murni tetap dapat dijalankan tanpa dependency HTTP.
- **Prompt:**
  ```text
  Konteks:
  Berikut implementasi validator KRS di `app/services/krs_validators.py` pada proyek SEVIMA Mini (pytest sudah terkonfigurasi di `pytest.ini` dan `tests/conftest.py`).

  Tugas:
  Buat file tes `tests/test_krs_validators.py` memakai pytest (pola AAA, data dummy seperti Budi dan mata kuliah contoh):
  1. Tes parametrik untuk `ConflictValidator` mencakup seluruh kasus batas:
     - Bertumpuk sebagian (Senin 08.00-10.30 vs Senin 09.00-11.00) -> bentrok
     - Satu jadwal di dalam jadwal lain (Senin 08.00-12.00 vs Senin 09.00-10.00) -> bentrok
     - Jam persis sama (Senin 09.00-11.00 vs Senin 09.00-11.00) -> bentrok
     - Jadwal bersambung (Senin 09.00-11.30 vs Senin 11.30-13.00) -> TIDAK bentrok
     - Hari berbeda dengan jam sama (Senin 09.00-11.00 vs Selasa 09.00-11.00) -> TIDAK bentrok
     - Satu hari penuh dengan banyak jadwal (uji tidak bentrok vs bentrok di jadwal ke-N)
     - Pastikan pesan error menyebut kedua nama mata kuliah dan harinya.
  2. Tes untuk `SKSValidator`: total tepat 24 SKS -> lolos; total 25 SKS -> gagal dengan angka 25 dan 24 di pesan.
  3. Tes untuk `DuplicateValidator`: MK sama -> gagal dengan pesan "sudah ada di KRS" (bukan pesan SKS, walaupun SKS hampir penuh).
  4. Tes untuk `PrerequisiteValidator`:
     - Prasyarat lulus nilai A, B, atau C di semester sebelumnya -> lolos (memastikan tidak ada bug perbandingan string).
     - Prasyarat nilai D, E, atau NULL -> gagal.
     - Prasyarat diambil di semester yang SAMA -> gagal (harus semester sebelumnya).
     - Pastikan arah relationship `MataKuliah.prasyarat` tidak terbalik.
  ```
- **Output ringkas:**
  1. Pembaruan [tests/test_krs_validators.py](file:///home/zainun/git/istn/sevima-mini/tests/test_krs_validators.py) ke gaya `pytest` penuh dengan pola AAA (`# Arrange`, `# Act`, `# Assert`) dan fixture lokal (`skala_nilai_default`, `mahasiswa_budi`, `katalog_mk`) yang memanfaatkan `db` & `prodi_ti` dari `tests/conftest.py`:
     - 7 skenario parametrik `ConflictValidator` (bertumpuk sebagian, jadwal di dalam jadwal lain, jam persis sama, jadwal bersambung `11:30`/`11:30`, hari berbeda jam sama, serta 1 hari penuh berisi 4 jadwal untuk kasus tidak bentrok dan bentrok pada jadwal ke-4) lengkap dengan asersi kedua nama MK dan nama hari.
     - 2 tes `SKSValidator` (tepat `24` SKS lolos; `25` SKS gagal dengan angka `25` dan `24` di pesan).
     - 1 tes `DuplicateValidator` lewat rantai default pada kondisi SKS hampir penuh (`22 + 3 = 25`), membuktikan pesan error adalah `"sudah ada di KRS"` (bukan pesan SKS).
     - 8 tes `PrerequisiteValidator` (parametrik lulus `A`/`B`/`C`, parametrik gagal `D`/`E`/`None`, gagal jika diambil di semester sama `20251`, serta verifikasi arah relationship `MataKuliah.prasyarat` tidak terbalik).
     - 1 tes kontrak imutabilitas `ValidationResult` dan validasi `build_chain([])`.
  2. Perbaikan [tests/conftest.py](file:///home/zainun/git/istn/sevima-mini/tests/conftest.py): memindahkan `from fastapi.testclient import TestClient` dan `from app.main import app` ke dalam fixture `client(db)` (*lazy import*) sehingga koleksi `pytest` tidak gagal saat `fastapi` tidak digunakan oleh tes domain/model murni.
  3. Verifikasi langsung `pytest -v tests/test_krs_validators.py` menghasilkan **`19 passed in 1.06s`**.
- **Keputusan Arsitektur Utama:**
  1. **Parametrized Boundary Testing:** Memakai `@pytest.mark.parametrize` dengan `ids` eksplisit untuk memetakan seluruh kombinasi batas interval jadwal dan skala nilai tanpa duplikasi boilerplate tes.
  2. **Decoupled Test Harness (`conftest.py` Lazy Import):** Menjaga pemisahan antara tes domain murni (SQLAlchemy) dan tes HTTP (FastAPI `TestClient`) di lapisan fixture sehingga tes unit tetap cepat dan independen dari framework web.
- **Commit terkait:** `b983a58` - `test(krs): refactor KRS validator tests to parametrized pytest AAA suite and lazy-load FastAPI in conftest [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Suite uji validator KRS perlu disajikan dalam format `pytest` parametrik berpola AAA yang terintegrasi dengan `conftest.py`, namun import top-level `fastapi.testclient` di `tests/conftest.py` sempat menghambat eksekusi tes domain murni ketika `fastapi` belum terpasang di Python sistem.
- **Plan:** Menulis ulang seluruh kasus batas `ConflictValidator`, `SKSValidator`, `DuplicateValidator`, dan `PrerequisiteValidator` menggunakan `@pytest.mark.parametrize` dan fixture Budi/katalog MK, lalu memindahkan import `TestClient` dan `app` menjadi *lazy import* di dalam fixture `client`.
- **Act:** Memperbarui `tests/test_krs_validators.py` dan `tests/conftest.py`, menjalankan `pytest -v tests/test_krs_validators.py` (19/19 passed), melakukan commit, serta mencatatnya pada log penggunaan AI.
- **Reflect:** Isolasi dependency framework web di level fixture `conftest.py` melengkapi isolasi domain pada `app/services/krs_validators.py`, sehingga seluruh lapisan bisnis KRS dapat diuji cepat secara mandiri.

---

### Prompt #5 (versi: V5 - Implementasi `KRSManager`, Penguncian Baris `with_for_update`, Mode Collect-All Bebas N+1 & Unit Test)
- **Tanggal / alat AI:** 20 Desember 2026 / Antigravity (Gemini)
- **Tujuan:** Mengimplementasikan kelas domain `KRSManager` beserta custom exceptions (`KRSError`, `KRSNotFoundError`, `KRSStatusError`, `KRSValidationError`, `CourseNotFoundError`) di [app/services/krs_manager.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_manager.py) mengikuti standar transaksi Minggu 4 (`with_for_update()`, satu transaksi atomik, `commit()` sekali di akhir, tanpa dependency FastAPI/`HTTPException`), ditambah dukungan mode *collect-all* bebas N+1 (`validate_krs`) dan suite uji [tests/test_krs_manager.py](file:///home/zainun/git/istn/sevima-mini/tests/test_krs_manager.py).
- **Prompt:**
  ```text
  Konteks:
  Melanjutkan proyek SEVIMA Mini dengan `app/models/krs.py`, `app/services/krs_queries.py`, dan `app/services/krs_validators.py`.
  Pola transaksi proyek ini mengikuti standar Minggu 4 (`with_for_update()`, satu transaksi, commit sekali di akhir).

  Tugas:
  Buat kelas `KRSManager` beserta custom exception (`KRSError`, `KRSNotFoundError`, `KRSStatusError`, `KRSValidationError`, `CourseNotFoundError`) di `app/services/krs_manager.py`:
  1. Konstruktor menerima `db: Session` dan `validators: list[Validator] | None = None` (dependency injection; default memakai `create_default_krs_validators()`), lalu menyusun chain memakai `build_chain`.
  2. `_krs_terkunci(nim: str, semester: str) -> KRS`: pastikan mahasiswa dengan `nim` ada di `calon_mahasiswa`, cari baris `KRS` dengan `.with_for_update()`, buat `draft` jika belum ada, dan tangani race condition (`IntegrityError` -> rollback / ambil ulang dengan `with_for_update`).
  3. `add_course(nim, semester, kode_mk) -> KRSDetail`: kunci KRS -> penjaga status `draft`/`revision` -> cek `MataKuliah` -> rantai validator fail-fast -> insert `KRSDetail` & `commit()` sekali -> tangkap `IntegrityError` sebagai jaring pengaman UNIQUE `(krs_id, kode_mk)`.
  4. `remove_course(nim, semester, kode_mk) -> None`: kunci KRS -> cek status -> hapus `KRSDetail` -> commit sekali.
  5. `validate_krs(nim, semester) -> list[dict]` (mode collect-all sebelum submit): tidak berhenti di kegagalan pertama, memanggil `_check` tiap validator untuk seluruh MK, kumpulkan semua pesan error terurut per MK, bebas N+1.
  6. Batasan: tidak boleh mengenal FastAPI/`HTTPException`; belum membuat `submit_krs` dan `approve_krs`.

  Di akhir, jelaskan singkat: mengapa baris KRS harus dikunci (`with_for_update`), kapan kunci dilepas, dan mengapa validasi + insert wajib dalam satu transaksi.
  ```
- **Output ringkas:**
  1. Implementasi [app/services/krs_manager.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_manager.py):
     - Hirarki custom exception: `KRSError` sebagai base, dengan turunan `KRSNotFoundError`, `KRSStatusError`, `KRSValidationError`, dan `CourseNotFoundError`.
     - `KRSManager(db, validators=None)` dengan dependency injection validator dan penyusunan rantai lewat `build_chain`.
     - `_krs_terkunci(nim, semester)` dengan validasi eksistensi NIM di `calon_mahasiswa`, penguncian `SELECT ... FOR UPDATE`, pembuatan otomatis `KRS` berstatus `draft`, serta pemulihan *race condition* (`IntegrityError` → `rollback()` → re-select `with_for_update()`).
     - `add_course()` & `remove_course()` dalam satu transaksi atomik (`commit()` sekali di akhir, `rollback()` saat domain error/konflik integritas sehingga kunci segera dilepas dan tidak meninggalkan `KRS` yatim).
     - `validate_krs()` dalam mode *collect-all* yang memanggil `_check()` seluruh validator untuk tiap MK (terurut per `kode_mk`) dengan jumlah query konstan (4 query, bebas N+1).
  2. Penambahan query batch `prasyarat_belum_lulus_batch()` pada [app/services/krs_queries.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_queries.py) dan dukungan cache opsional `unmet_prerequisites_cache` pada `KRSContext` / `PrerequisiteValidator` di [app/services/krs_validators.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_validators.py) serta ekspor di [app/services/__init__.py](file:///home/zainun/git/istn/sevima-mini/app/services/__init__.py).
  3. Penambahan 15 tes baru pada [tests/test_krs_manager.py](file:///home/zainun/git/istn/sevima-mini/tests/test_krs_manager.py); hasil eksekusi `pytest -v tests/test_krs_validators.py tests/test_krs_manager.py` menunjukkan **`34 passed in 1.83s`**.
- **Keputusan Arsitektur Utama:**
  1. **Header Row Lock sebagai Mutex Per-(NIM, Semester):** Mengunci baris `krs` dengan `with_for_update()` menserialisasi mutasi paralel pada KRS mahasiswa yang sama sehingga anomali *write skew* (total SKS > 24 atau jadwal bentrok dari 2 request bersamaan) mustahil terjadi.
  2. **Batch Preload untuk Collect-All Bebas N+1:** Menyediakan `prasyarat_belum_lulus_batch()` + `unmet_prerequisites_cache` di `KRSContext` memungkinkan `validate_krs()` tetap menggunakan `validator._check(ctx)` (konsisten dengan DI validator kustom) tanpa menjalankan query SQL di dalam perulangan mata kuliah.
- **Commit terkait:** `62d0a3b` - `feat(krs): implement KRSManager with row locking, single-transaction mutations, and collect-all validation [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Menggabungkan validator *fail-fast* (`add_course`) dan mode *collect-all* (`validate_krs`) pada satu manager membutuhkan perhatian khusus pada dua aspek: integritas konkurensi (penguncian baris + rollback bersih saat error) dan pencegahan N+1 ketika memvalidasi banyak mata kuliah sekaligus.
- **Plan:** Menerapkan `_krs_terkunci()` dengan `with_for_update()` dan penanganan `IntegrityError` untuk *race condition*, menyatukan validasi dan mutasi ke satu `commit()`, serta menambahkan batch query prasyarat agar `validate_krs()` mengeksekusi jumlah query konstan.
- **Act:** Mengimplementasikan `app/services/krs_manager.py`, menambahkan `prasyarat_belum_lulus_batch()` di `krs_queries.py`, memperluas `KRSContext` dengan cache opsional, menulis 15 unit test di `tests/test_krs_manager.py` (termasuk verifikasi jumlah query = 4 dan AST bebas FastAPI), dan memastikan 34/34 tes pytest lulus.
- **Reflect:** Pengujian langsung terhadap jumlah query SQL (`before_cursor_execute`) dan simulasi *race condition* `IntegrityError` memastikan jaminan konkurensi serta performa bebas N+1 benar-benar terbukti secara empiris.

---

### Prompt #6 (versi: V6 - Skema Pydantic v2, Router Tipis FastAPI `/api/krs`, Registrasi `main.py` & Perluasan Dummy Seed)
- **Tanggal / alat AI:** 20 Desember 2026 / Antigravity (Gemini)
- **Tujuan:** Membuat skema Pydantic v2 di [app/schemas/krs.py](file:///home/zainun/git/istn/sevima-mini/app/schemas/krs.py), router tipis FastAPI di [app/routers/krs.py](file:///home/zainun/git/istn/sevima-mini/app/routers/krs.py) (prefix `/api/krs`, tag `"Kartu Rencana Studi (KRS)"`, penerjemahan domain exception `KRSManager` ke HTTP 404/409/400 tanpa business logic di router), mendaftarkannya di [app/main.py](file:///home/zainun/git/istn/sevima-mini/app/main.py), serta memperluas data dummy mata kuliah di [app/seed.py](file:///home/zainun/git/istn/sevima-mini/app/seed.py) untuk mendukung uji coba jadwal bentrok, jadwal bersambung, dan batas > 24 SKS.
- **Prompt:**
  ```text
  Konteks:
  Melanjutkan proyek SEVIMA Mini. Router PMB ada di `app/routers/pmb.py` (prefix `/api/pmb`), dan registered di `app/main.py`. Service `KRSManager` ada di `app/services/krs_manager.py` (tanpa pengetahuan HTTP).

  Tugas:
  1. Buat schema Pydantic v2 di `app/schemas/krs.py` untuk request/response:
     - `AddCourseRequest` (`nim`, `semester` format 5 karakter, `kode_mk`)
     - `KRSDetailOut`, `KRSOut`, dan `KRSValidationReportOut` (daftar error untuk `validate_krs`).
  2. Buat router tipis di `app/routers/krs.py` dengan prefix `/api/krs` dan tag `"Kartu Rencana Studi (KRS)"`:
     - `POST /api/krs/courses` -> memanggil `KRSManager.add_course(...)`
     - `DELETE /api/krs/{nim}/{semester}/courses/{kode_mk}` -> memanggil `KRSManager.remove_course(...)`
     - `GET /api/krs/{nim}/{semester}/validate` -> memanggil `KRSManager.validate_krs(...)`
     - `GET /api/krs/{nim}/{semester}` -> melihat isi KRS beserta total SKS.
  3. Router HANYA menerjemahkan exception dari `KRSManager` (`CourseNotFoundError`/`KRSNotFoundError` -> 404, `KRSStatusError` -> 409, `KRSValidationError` -> 400) ke `HTTPException`. Tidak ada business logic di router.
  4. Daftarkan router KRS di `app/main.py`.
  ```
- **Output ringkas:**
  1. Skema Pydantic v2 pada [app/schemas/krs.py](file:///home/zainun/git/istn/sevima-mini/app/schemas/krs.py) dan ekspor pada [app/schemas/__init__.py](file:///home/zainun/git/istn/sevima-mini/app/schemas/__init__.py):
     - `AddCourseRequest` dengan validasi panjang & pola semester 5 karakter (`YYYY1`/`YYYY2`) serta pembersihan whitespace.
     - `MataKuliahOut`, `KRSDetailOut`, `KRSOut` (dengan `@computed_field total_sks`), `KRSValidationIssueOut`, dan `KRSValidationReportOut`.
  2. Penambahan metode eager-loading `KRSManager.get_krs(nim, semester)` di [app/services/krs_manager.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_manager.py) (`selectinload(KRS.details).joinedload(KRSDetail.mata_kuliah)`) agar `GET /api/krs/{nim}/{semester}` tetap bebas business logic di router dan bebas N+1.
  3. Router tipis FastAPI pada [app/routers/krs.py](file:///home/zainun/git/istn/sevima-mini/app/routers/krs.py) (diekspor di [app/routers/__init__.py](file:///home/zainun/git/istn/sevima-mini/app/routers/__init__.py)) dengan helper `_handle_krs_error()` yang memetakan `CourseNotFoundError`/`KRSNotFoundError` → 404, `KRSStatusError` → 409, dan `KRSValidationError` → 400.
  4. Registrasi `app.include_router(krs_router)` di [app/main.py](file:///home/zainun/git/istn/sevima-mini/app/main.py) serta pembatasan override pesan `string_pattern_mismatch` khusus untuk field `phone`.
  5. Perluasan data dummy mata kuliah di [app/seed.py](file:///home/zainun/git/istn/sevima-mini/app/seed.py) (`IF102` uji bentrok jadwal, `IF103` uji jadwal bersambung, serta `IF104`–`IF108` & `KU101` untuk total pool 30 SKS non-bentrok guna uji batas > 24 SKS) dan penyelarasan mock SQLAlchemy 2.0 di [tests/test_coverage_edge_cases.py](file:///home/zainun/git/istn/sevima-mini/tests/test_coverage_edge_cases.py).
  6. Verifikasi: seluruh 4 endpoint live FastAPI + pemetaan 400/404/409 + skema OpenAPI terverifikasi via `TestClient`, dan 74/74 tes pytest lintas PMB & KRS lulus.
- **Keputusan Arsitektur Utama:**
  1. **Strict Thin Controller Pattern:** Router hanya memanggil satu metode `KRSManager` per endpoint dan menerjemahkan domain exception lewat `_handle_krs_error()`, menjaga pemisahan penuh antara transport HTTP dan aturan bisnis KRS.
  2. **Computed Field `total_sks` + Eager Loading:** Menghitung `total_sks` via Pydantic v2 `@computed_field` di `KRSOut` atas relasi `details.mata_kuliah` yang sudah dimuat secara eager oleh `KRSManager.get_krs()`, mencegah N+1 query saat serialisasi respons JSON.
- **Commit terkait:** `7c5ca9c` - `feat(krs): add Pydantic v2 schemas, thin FastAPI router, and register /api/krs endpoints [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Integrasi router KRS ke `app/main.py` menyingkap dua hal penting: handler `RequestValidationError` lama sebelumnya menimpa semua `string_pattern_mismatch` sebagai error nomor HP, dan pengujian menyeluruh menangkap tes mock lama `test_seed_data_initial_insert_and_exception` yang masih memakai `db.query` gaya SQLAlchemy 1.x.
- **Plan:** Membangun skema Pydantic v2 dan router tipis `/api/krs` dengan pemetaan exception terpusat, menambahkan `get_krs()` eager di `KRSManager`, membatasi handler pattern error khusus `phone`, memperluas dummy seed > 24 SKS, dan menyelaraskan tes mock seed ke SQLAlchemy 2.0.
- **Act:** Membuat `app/schemas/krs.py` dan `app/routers/krs.py`, mendaftarkan router di `app/main.py`, memperbarui `app/seed.py` dan `tests/test_coverage_edge_cases.py`, memverifikasi keempat endpoint lewat `TestClient` serta seluruh suite `pytest`, lalu melakukan commit dan pencatatan log AI.
- **Reflect:** Menjalankan suite pengujian lintas modul (`PMB + KRS`) sebelum commit sangat bernilai untuk menangkap regresi tak terduga seperti perbedaan mock API SQLAlchemy 1.x vs 2.0 dan benturan handler validasi global.

---

### Prompt #7 (versi: V7 - Audit Kritis Modul KRS & Perbaikan Menyeluruh: Gap-Lock Deadlock, Indeks Covering, Validasi Collect-All & Path Parameter)
- **Tanggal / alat AI:** 20 Desember 2026 / Antigravity (Gemini)
- **Tujuan:** Melakukan audit kritis terhadap seluruh kode modul KRS (`app/models/krs.py`, migrasi Alembic KRS, `app/services/krs_queries.py`, `app/services/krs_validators.py`, `app/services/krs_manager.py`, dan `app/routers/krs.py`) pada 9 aspek risiko (arah relasi prasyarat, jadwal bentrok, perbandingan nilai/NULL, batas 24 SKS, N+1, atomisitas transaksi, row locking & race condition, isolasi HTTP, dan perbedaan SQLite vs MySQL), lalu menerapkan seluruh perbaikan beserta migrasi Alembic `20261220_0004` dan tes regresi.
- **Prompt:**
  ```text
  Tinjau seluruh kode modul KRS yang baru kita buat (`app/models/krs.py`, migrasi Alembic KRS, `app/services/krs_queries.py`, `app/services/krs_validators.py`, `app/services/krs_manager.py`, dan `app/routers/krs.py`).

  Sebutkan kelemahan terbesar, diurutkan dari yang paling berisiko. Periksa khusus:
  1. Relationship `prasyarat` yang terbalik (`primaryjoin` vs `secondaryjoin`).
  2. Jadwal bentrok yang hanya membandingkan `jam_mulai` atau salah pakai `<=` untuk jadwal bersambung.
  3. Nilai huruf dibandingkan sebagai string, atau `nilai IS NULL` lolos prasyarat.
  4. Tepat 24 SKS salah ditolak, atau angka 24 hardcoded di luar konstanta.
  5. Query di dalam perulangan (N+1) di `PrerequisiteValidator` atau `validate_krs`.
  6. Validasi dan insert tidak berada dalam satu transaksi, atau `commit()` dipanggil terlalu awal.
  7. Baris KRS tidak dikunci (`with_for_update`), atau race condition saat KRS pertama kali dibuat.
  8. Kebocoran concern HTTP di `KRSManager`.
  9. Perbedaan perilaku row locking antara SQLite dan MySQL.

  JANGAN memperbaiki kode dulu, hanya berikan kritik tajam dan spesifik beserta baris/file-nya.

  [Dilanjutkan instruksi pengguna:]
  oke sekarang kamu pebaiki dan coba test lagi
  ```
- **Output ringkas:**
  1. **Mitigasi Gap-Lock Deadlock (MySQL 1213) & Konflik Lock SQLite** di [app/services/krs_manager.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_manager.py):
     - Menambahkan `_inisialisasi_krs_atomik()` (atomic UPSERT `ON DUPLICATE KEY UPDATE` untuk MySQL / `ON CONFLICT DO NOTHING` untuk SQLite / savepoint fallback) sebelum `SELECT ... FOR UPDATE` agar InnoDB mengambil Record Lock murni, bukan Gap Lock.
     - Menambahkan `_run_with_lock_retry()` (maksimal 3 percobaan dengan rollback bersih) untuk menangani `OperationalError` sementara (MySQL 1213/1205 & SQLite `database is locked`).
  2. **Eliminasi Blind Masking `IntegrityError`** di [app/services/krs_manager.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_manager.py): membedakan error `UNIQUE` (`KRSValidationError`), error `FOREIGN KEY` (`CourseNotFoundError`), dan error integritas lainnya (`KRSError`).
  3. **Penguatan Integritas Riwayat Prasyarat, Nilai Huruf & Indeks**:
     - Menambahkan filter `KRS.status == KRSStatus.APPROVED` pada `prasyarat_belum_lulus()`, `PRASYARAT_BELUM_LULUS_SQL`, dan `prasyarat_belum_lulus_batch()` di [app/services/krs_queries.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_queries.py).
     - Menambahkan `CheckConstraint("nilai IS NULL OR nilai IN ('A', 'B', 'C', 'D', 'E')", name="ck_krs_detail_nilai")`, covering index `ix_krs_detail_krs_mk_nilai (krs_id, kode_mk, nilai)`, dan menghapus indeks prefix kiri redundan (`ix_krs_nim`, `ix_krs_detail_krs_id`) pada [app/models/krs.py](file:///home/zainun/git/istn/sevima-mini/app/models/krs.py) serta migrasi Alembic [app/alembic/versions/20261220_0004_optimize_krs_indexes_and_constraints.py](file:///home/zainun/git/istn/sevima-mini/app/alembic/versions/20261220_0004_optimize_krs_indexes_and_constraints.py).
  4. **Penyempurnaan Collect-All, Enkapsulasi & Keamanan `build_chain()`** di [app/services/krs_validators.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_validators.py) & [app/services/krs_manager.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_manager.py):
     - Antarmuka publik `check_single()`, `check_all()` (menangkap seluruh tabrakan jadwal sekaligus di `ConflictValidator`), hook polimorfik `prepare_batch()` (Open/Closed Principle untuk validator kustom bebas N+1), dan `is_krs_level = True` pada `SKSValidator` agar error SKS dilaporkan tepat sekali di level KRS.
     - Validasi anti-duplikat instance dan reset `validators[-1]._next = None` di `build_chain()`.
  5. **Validasi Path Parameter `semester`** di [app/routers/krs.py](file:///home/zainun/git/istn/sevima-mini/app/routers/krs.py) (`pattern=r"^\d{4}[12]$"`) dan handler error ramah di [app/main.py](file:///home/zainun/git/istn/sevima-mini/app/main.py).
  6. **Verifikasi Menyeluruh:** Migrasi `20261220_0004` (`upgrade head → downgrade -1 → upgrade head`) sukses; suite tes KRS baru & eksisting ([tests/test_krs_validators.py](file:///home/zainun/git/istn/sevima-mini/tests/test_krs_validators.py), [tests/test_krs_manager.py](file:///home/zainun/git/istn/sevima-mini/tests/test_krs_manager.py), [tests/test_api_krs.py](file:///home/zainun/git/istn/sevima-mini/tests/test_api_krs.py)) **46 passed** dan seluruh suite PMB **68 passed** (**total 114/114 passed**).
- **Keputusan Arsitektur Utama:**
  1. **UPSERT-Before-Lock Pattern untuk InnoDB:** Menyamakan pola anti-deadlock modul KRS dengan `generate_nim()` (ADR-004) agar baris KRS selalu ada sebelum `SELECT ... FOR UPDATE` sehingga Gap-Lock Deadlock 1213 tereliminasi di produksi MySQL.
  2. **Polymorphic Batch & Level-Aware Collect-All (`prepare_batch`, `check_all`, `is_krs_level`):** Menghilangkan pelanggaran enkapsulasi (`_check`) dan hardcoding `isinstance` di `KRSManager`, sekaligus menghasilkan laporan validasi yang akurat (tanpa duplikasi error SKS per-MK dan tanpa kehilangan bentrok jadwal ke-2).
- **Commit terkait:** `bf3f561` - `fix(krs): eliminate gap-lock deadlock, harden constraints, indexes, collect-all mode, and path validation [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Audit kritis secara sistematis mengungkap celah produksi yang tidak terlihat saat uji fungsional dasar di SQLite: Gap-Lock Deadlock 1213 MySQL saat KRS pertama dibuat bersamaan, blind masking FK error sebagai duplikat MK, lolosnya KRS historis berstatus `draft` pada cek prasyarat, duplikasi error SKS $N$ kali di `validate_krs()`, serta ketiadaan validasi regex `semester` pada path parameter.
- **Plan:** Memperbaiki seluruh temuan berurut dari risiko tertinggi: atomic UPSERT + retry deadlock, inspeksi spesifik `IntegrityError`, filter `status='approved'` + CHECK constraint `nilai` + migrasi indeks covering `20261220_0004`, metode polimorfik `prepare_batch`/`check_all`/`is_krs_level`, validasi `Path` semester, serta tes regresi lengkap.
- **Act:** Menerapkan seluruh perbaikan pada 6 berkas aplikasi + 1 migrasi Alembic baru + 3 berkas tes (termasuk `tests/test_api_krs.py`), memverifikasi siklus migrasi `upgrade/downgrade/upgrade`, dan menjalankan seluruh 114 tes pytest lintas modul PMB & KRS (100% lulus).
- **Reflect:** Memisahkan fase *review-only audit* sebelum *fix* memungkinkan identifikasi kelemahan konkurensi dan desain OOP secara mendalam; seluruh 114 tes hijau mengonfirmasi modul KRS kini kokoh baik untuk SQLite pengembangan maupun MySQL InnoDB produksi.

---

### Prompt #8 (versi: V8 - Skrip Uji Konkurensi KRS `threading.Barrier` & Perbaikan MySQL InnoDB `REPEATABLE READ` Stale Snapshot)
- **Tanggal / alat AI:** 20 Desember 2026 / Antigravity (Gemini)
- **Tujuan:** Membuat skrip uji konkurensi manual [scripts/test_concurrent_krs.py](file:///home/zainun/git/istn/sevima-mini/scripts/test_concurrent_krs.py) memakai `requests`, `threading`, dan `threading.Barrier` untuk menembakkan 2 request paralel `POST /api/krs/courses` (+3 SKS vs +3 SKS pada kondisi awal KRS Budi 21 SKS) terhadap server multi-worker MySQL, serta memperbaiki temuan empiris *write skew* 27 SKS akibat *stale MVCC snapshot* di MySQL InnoDB `REPEATABLE READ`.
- **Prompt:**
  ```text
  Konteks:
  Endpoint `POST /api/krs/courses` pada proyek SEVIMA Mini (berjalan terhadap MySQL untuk menguji `SELECT ... FOR UPDATE`, mengikuti pola `scripts/test_concurrent_approval.py` dari Minggu 4).

  Tugas:
  Buat skrip Python `scripts/test_concurrent_krs.py` menggunakan `requests` dan `threading` (dengan `threading.Barrier` agar kedua request benar-benar menembak server pada milidetik yang sama):
  1. Gunakan data dummy (mahasiswa "Budi", semester `"20251"`).
  2. Asumsikan/siapkan kondisi awal KRS Budi sudah terisi 21 SKS.
  3. Kirim 2 request paralel `POST /api/krs/courses` untuk dua mata kuliah berbeda yang masing-masing berbobot 3 SKS (mis. Statistika 3 SKS dan Basis Data 3 SKS) — ulangi untuk beberapa ronde uji jika perlu.
  4. Verifikasi otomatis:
     - Tepat 1 request berhasil (HTTP 201/200) dan 1 request ditolak (HTTP 400) dengan pesan "Total SKS 27 melebihi batas 24".
     - Total SKS akhir di database TIDAK PERNAH melebihi 24.
  5. Jelaskan cara menjalankannya terhadap MySQL dan bukti apa yang perlu di-screenshot untuk `perbaikan/minggu-05/README.md`.
  ```
- **Output ringkas:**
  1. Skrip uji konkurensi [scripts/test_concurrent_krs.py](file:///home/zainun/git/istn/sevima-mini/scripts/test_concurrent_krs.py):
     - Otomatis mendaftarkan & menyetujui mahasiswa dummy `"Budi"` (atau menerima `--nim` eksisting), menyiapkan KRS semester `"20251"` hingga tepat **21 SKS** (8 mata kuliah dasar non-bentrok), lalu menembakkan `N` ronde paralel menggunakan `threading.Barrier(2)` untuk `IF202` (Basis Data, 3 SKS) vs `IF107` (Rekayasa Perangkat Lunak, 3 SKS).
     - Memverifikasi otomatis tiap ronde: tepat 1 HTTP `201` + 1 HTTP `400 "Total SKS 27 melebihi batas 24"` dan `total_sks <= 24` di database, lalu mereset MK pemenang sebelum ronde berikutnya.
  2. **Temuan Empiris Kritis di MySQL & Perbaikan pada [app/services/krs_manager.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_manager.py#L207-L261):**
     - Saat dijalankan terhadap MySQL multi-worker, skrip berhasil menangkap *write skew* (27 SKS pada 4 dari 5 ronde) akibat mekanisme **MySQL InnoDB `REPEATABLE READ` MVCC**: `SELECT` pertama pada `calon_mahasiswa` membekukan snapshot transaksi di 21 SKS sebelum `FOR UPDATE` pada `krs`, sehingga `SELECT` non-locking berikutnya pada `krs_detail` tetap membaca snapshot lama 21 SKS meski sudah mengantre di kunci `krs`.
     - Perbaikan: menambahkan `current_read=True` pada `_ambil_mk_dalam_krs()` di jalur mutasi `add_course()` dengan melakukan locking read `SELECT krs_detail.kode_mk ... WHERE krs_id = :id FOR UPDATE` (*current read* yang selalu melihat baris committed terbaru) lalu membaca master `mata_kuliah` secara terpisah (`WHERE kode_mk IN (...)`) tanpa mengunci tabel `mata_kuliah` untuk mahasiswa lain.
  3. **Verifikasi Pasca-Perbaikan:** Eksekusi **10 ronde paralel** terhadap MySQL live (`uvicorn --workers 4`) lolos **10/10 ronde** (`Total SKS di DB = 24 SKS`, 0 *write skew*), dan seluruh **46/46 tes pytest KRS** tetap lulus.
- **Keputusan Arsitektur Utama:**
  1. **Current Read pada Tabel Child (`krs_detail FOR UPDATE`) di `REPEATABLE READ`:** Membuktikan secara empiris bahwa mengunci baris header `krs` saja tidak cukup di InnoDB `REPEATABLE READ` jika bacaan `krs_detail` tetap berupa *consistent non-locking snapshot read*; `SELECT ... FOR UPDATE` pada `krs_detail` milik `krs_id` tersebut memaksa *current read* tanpa menimbulkan kontensi lock pada tabel `mata_kuliah`.
- **Commit terkait:** `4a84439` - `feat(krs): add concurrent KRS test script and fix MySQL InnoDB REPEATABLE READ write skew [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Pengujian unit di SQLite tidak dapat mereproduksi semantik MVCC `REPEATABLE READ` milik MySQL InnoDB; saat skrip `test_concurrent_krs.py` dijalankan langsung terhadap MySQL dengan `uvicorn --workers 4`, terbukti terjadi *write skew* 27 SKS karena bacaan `krs_detail` menggunakan snapshot MVCC lama.
- **Plan:** Memaksa *current read* pada `krs_detail` milik `krs_id` di dalam `add_course()` memakai `.with_for_update()` sembari memisahkan query baca tabel master `mata_kuliah` agar tidak memblokir transaksi mahasiswa lain, lalu menguji ulang 10 ronde paralel langsung ke MySQL.
- **Act:** Membuat `scripts/test_concurrent_krs.py`, memperbaiki `_ambil_mk_dalam_krs(..., current_read=True)` di `app/services/krs_manager.py`, memverifikasi 10/10 ronde paralel di MySQL multi-worker (`24 SKS`, 0 anomali) dan 46/46 tes pytest KRS, lalu melakukan commit dan pencatatan log AI.
- **Reflect:** Pengujian konkurensi empiris terhadap mesin basis data produksi (MySQL InnoDB multi-worker) adalah jaring pengaman yang tak tergantikan—satu kali eksekusi langsung mengungkap *subtle MVCC write skew bug* yang tidak terdeteksi oleh seluruh 114 unit test in-memory SQLite.

---

## AI Usage Log: Minggu 6

### Prompt #1 (versi: V1 - State Machine KRS, Optimistic Locking `version_id_col`, Model `KRSLog` & `Notifikasi`, dan Migrasi Alembic `20261220_0005`)
- **Tanggal / alat AI:** 20 Desember 2026 / Antigravity (Gemini)
- **Tujuan:** Memperbarui model `KRS` di `app/models/krs.py` dengan state machine berbasis tabel transisi dictionary (`TRANSISI`, `TransitionError`, `cek_transisi()`, `transition()`), penguncian optimis (`version` + `version_id_col`), kolom audit workflow (`submitted_at`, `approved_at`, `diubah_pada`, `catatan_revisi`), serta menambahkan model `KRSLog` dan `Notifikasi` beserta ekspornya di `app/models/__init__.py` dan migrasi Alembic `20261220_0005` yang aman di SQLite (`render_as_batch`) dan MySQL.
- **Prompt:**
  ```text
  Anda adalah arsitek OOP dan backend engineer Python senior.

  Konteks:
  Melanjutkan proyek "SEVIMA Mini" (FastAPI, SQLAlchemy 2.0, Alembic).
  Kondisi proyek saat ini:
  - Model KRS ada di `app/models/krs.py` dengan enum `KRSStatus` (DRAFT="draft", SUBMITTED="submitted", APPROVED="approved", REVISION="revision") dan kolom `dosen_pa: Mapped[Optional[str]]`.
  - Revisi Alembic terakhir adalah `20261220_0004` di `app/alembic/versions/`.

  Tugas:
  1. Perbarui `app/models/krs.py` (dan ekspor model baru di `app/models/__init__.py`):
     - Definisikan domain exception `TransitionError` (atau impor dari modul exception bersama agar tidak circular import).
     - Definisikan tabel transisi sebagai dictionary `TRANSISI`: kunci `(KRSStatus, str)` dengan aktor `"mahasiswa"` atau `"dosen_pa"`, nilai `frozenset[KRSStatus]`:
       * (DRAFT, "mahasiswa") -> {SUBMITTED}
       * (SUBMITTED, "dosen_pa") -> {APPROVED, REVISION}
       * (REVISION, "mahasiswa") -> {SUBMITTED}
       * APPROVED adalah status akhir (tidak ada transisi keluar).
     - Pada kelas `KRS`:
       * Tambahkan method `cek_transisi(self, target: KRSStatus, aktor: str) -> None` menggunakan `TRANSISI.get((self.status, aktor), frozenset())`; jika target tidak ada, raise `TransitionError` berbahasa Indonesia yang jelas (contoh: `"Transisi tidak diizinkan: draft -> approved untuk aktor 'mahasiswa'."`).
       * Tambahkan method `transition(self, target: KRSStatus, aktor: str) -> None` yang memanggil `self.cek_transisi(target, aktor)` lalu mengubah `self.status = target`. Ini SATU-SATUNYA tempat status boleh diubah.
       * Tambahkan kolom penguncian optimis `version: Mapped[int]` (default=1, nullable=False) dengan `__mapper_args__ = {"version_id_col": version}` agar SQLAlchemy otomatis menaikkan version pada setiap UPDATE dan melempar `StaleDataError` jika version berubah.
       * Tambahkan kolom `submitted_at: Mapped[Optional[datetime]]`, `approved_at: Mapped[Optional[datetime]]`, `diubah_pada: Mapped[datetime]` (UTC, default & onupdate), dan `catatan_revisi: Mapped[Optional[str]]`.
     - Buat 2 model baru di `app/models/krs.py`:
       * `KRSLog` (`krs_log`): `id` (PK), `krs_id` (FK `krs.id`), `aksi` (String(30), mis. "submit"/"approve"/"revise"), `oleh` (String(50)), `catatan` (Text, nullable), `created_at` (DateTime UTC).
       * `Notifikasi` (`notifikasi`): `id` (PK), `nim` (FK `calon_mahasiswa.nim`), `pesan` (Text), `dibaca` (Boolean, default False), `created_at` (DateTime UTC).
  2. Buat migrasi Alembic baru (`down_revision = "20261220_0004"`) untuk menambah kolom-kolom baru di `krs` serta membuat tabel `krs_log` dan `notifikasi`, lengkap dengan `upgrade()` dan `downgrade()` yang aman di SQLite (`render_as_batch`) dan MySQL.
  3. Larangan: jangan gunakan rangkaian `if` untuk tabel transisi; jangan ubah status langsung di luar `transition()`.

  Format output: kode per file, lalu penjelasan singkat cara kerja `version_id_col` dan kenapa `transition()` dipisah dari `cek_transisi()`.
  ```
- **Output ringkas:**
  1. Pembaruan [app/models/krs.py](file:///home/zainun/git/istn/sevima-mini/app/models/krs.py) dan ekspor pada [app/models/__init__.py](file:///home/zainun/git/istn/sevima-mini/app/models/__init__.py):
     - Penambahan `TransitionError`, tabel transisi `TRANSISI: dict[tuple[KRSStatus, str], frozenset[KRSStatus]]` tanpa rangkaian `if`, serta method `KRS.cek_transisi()` dan `KRS.transition()`.
     - Penambahan kolom penguncian optimis `version: Mapped[int]` (`default=1`, `server_default=text("1")`, `nullable=False`) dengan `__mapper_args__ = {"version_id_col": version}` serta kolom `submitted_at`, `approved_at`, `diubah_pada` (UTC `default` & `onupdate`, `server_default=func.current_timestamp()`), dan `catatan_revisi`.
     - Penambahan model `KRSLog` (`krs_log`, FK `krs.id ON DELETE CASCADE`, relasi `KRS.logs`) dan `Notifikasi` (`notifikasi`, FK `calon_mahasiswa.nim ON DELETE CASCADE`, `dibaca` default `False` dengan `server_default=false()`).
  2. Migrasi Alembic baru [app/alembic/versions/20261220_0005_add_krs_workflow_columns_and_log_notifikasi.py](file:///home/zainun/git/istn/sevima-mini/app/alembic/versions/20261220_0005_add_krs_workflow_columns_and_log_notifikasi.py) (`down_revision = "20261220_0004"`):
     - Menambahkan 5 kolom baru pada `krs` via `op.batch_alter_table()` (`recreate="always"` di SQLite untuk mendukung `DEFAULT CURRENT_TIMESTAMP`) disertai context manager `_sqlite_disable_fk_for_batch()` yang menonaktifkan sementara `PRAGMA foreign_keys` di luar transaksi aktif lalu memverifikasi `PRAGMA foreign_key_check` agar `DROP TABLE krs` oleh batch mode SQLite tidak memicu `ON DELETE CASCADE` yang menghapus baris `krs_detail`.
     - Membuat tabel `krs_log` dan `notifikasi` lengkap dengan FK, PK, dan indeks; `downgrade()` menghapus `notifikasi` dan `krs_log` lebih dulu lalu menghapus 5 kolom `krs`.
  3. **Verifikasi Menyeluruh:**
     - Uji state machine penuh (`draft -> submitted -> revision -> submitted -> approved`, penolakan aktor/status ilegal dan status akhir `approved` dengan `TransitionError`), uji optimistic locking (`version` naik otomatis & sesi kedua dengan versi basi melempar `StaleDataError`), uji `KRSLog` dan `Notifikasi`.
     - Uji migrasi SQLite pada DB berisi data `krs` + `krs_detail` (`upgrade head -> downgrade 20261220_0004 -> upgrade head`): seluruh baris anak `krs_detail` terjaga 100%; DDL offline MySQL (`alembic upgrade/downgrade --sql`) terverifikasi memakai `DEFAULT CURRENT_TIMESTAMP` dan `DEFAULT 1` yang valid di MySQL 5.7/8.0.
     - Seluruh suite pengujian eksisting (`pytest -q`): **114/114 passed**.
- **Keputusan Arsitektur Utama:**
  1. **Table-Driven State Machine & Pemisahan `cek_transisi()` vs `transition()`:** Memisahkan validasi bebas efek samping (*fail-fast* sebelum pekerjaan mahal) dari satu-satunya titik mutasi `self.status`, dengan tabel `TRANSISI` deklaratif yang mudah diaudit tanpa percabangan `if/elif`.
  2. **Proteksi Data Anak Saat Batch Migration SQLite & Cross-Dialect `CURRENT_TIMESTAMP`:** Penggunaan `_sqlite_disable_fk_for_batch()` mencegah kehilangan data `krs_detail` akibat cascade saat Alembic recreate tabel `krs` di SQLite, sedangkan `func.current_timestamp()` menggantikan `func.now()` agar DDL `DEFAULT CURRENT_TIMESTAMP` valid di SQLite maupun MySQL.
- **Commit terkait:** `9465451` - `feat(krs): add KRS state machine, optimistic locking, KRSLog, Notifikasi, and migration 20261220_0005 [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Saat menguji migrasi pada SQLite berisi baris `krs` dan `krs_detail`, ditemukan dua jebakan produksi penting: (1) `batch_alter_table("krs", recreate="always")` dengan `PRAGMA foreign_keys = ON` secara diam-diam memicu `ON DELETE CASCADE` dan mengosongkan tabel `krs_detail`; (2) `sa.func.now()` mengompilasi `DEFAULT now()` di dialek MySQL yang tidak valid sebagai default kolom di MySQL 5.7/8.0.
- **Plan:** Membungkus `batch_alter_table("krs")` pada SQLite dengan penghentian sementara `PRAGMA foreign_keys = OFF` di luar transaksi aktif (diikuti `PRAGMA foreign_key_check` setelahnya), serta mengganti `func.now()` menjadi `func.current_timestamp()` dan `server_default=sa.text("1")` agar DDL murni valid di SQLite maupun MySQL.
- **Act:** Memperbarui `app/models/krs.py`, `app/models/__init__.py`, dan migrasi `20261220_0005`, memverifikasi ulang `upgrade`/`downgrade` SQLite berdata, DDL `--sql` MySQL, skenario `StaleDataError` + `TransitionError`, dan seluruh 114 tes pytest, lalu membuat commit.
- **Reflect:** Menguji migrasi menggunakan data anak nyata (*populated DB*) dan meninjau SQL offline lintas dialek (`--sql` MySQL) berhasil menangkap potensi *silent data loss* dan error sintaks MySQL sebelum menyentuh lingkungan produksi.

---

### Prompt #2 (versi: V2 - Hierarki Domain Exception Polimorfik KRS, Global Exception Handler & Penyederhanaan Router)
- **Tanggal / alat AI:** 20 Desember 2026 / Antigravity (Gemini)
- **Tujuan:** Memisahkan hierarki domain exception KRS ke modul bersih `app/services/krs_exceptions.py` dengan atribut polimorfik `status_code` (`400`/`403`/`404`/`409`), mere-export dari `app/services/krs_manager.py` demi kompatibilitas tes Minggu 5, mendaftarkan satu global exception handler `@app.exception_handler(KRSError)` di `app/main.py`, dan menghapus `_handle_krs_error()` manual di `app/routers/krs.py` sembari memastikan lapisan service tetap bebas FastAPI/`HTTPException`.
- **Prompt:**
  ```text
  Konteks:
  Proyek SEVIMA Mini di `app/services/krs_manager.py`, `app/routers/krs.py`, dan `app/main.py`.
  Saat ini sudah ada `KRSError`, `KRSNotFoundError`, `KRSStatusError`, `KRSValidationError`, `CourseNotFoundError`, serta tes Minggu 5 di `tests/test_krs_manager.py` dan `tests/test_api_krs.py`.

  Tugas:
  1. Buat modul exception bersih (mis. `app/services/krs_exceptions.py`, lalu re-export dari `app/services/krs_manager.py` agar impor lama tidak pecah) dengan hierarki polimorfik berbasis atribut `status_code`:
     - `KRSError(Exception)`: `status_code = 400` (base class)
     - `KRSValidationError(KRSError)`: `status_code = 400`
     - `ForbiddenError(KRSError)`: `status_code = 403` (bukan pemilik / bukan dosen PA-nya)
     - `KRSNotFoundError(KRSError)`: `status_code = 404`
     - `CourseNotFoundError(KRSError)`: `status_code = 404`
     - `TransitionError(KRSError)`: `status_code = 409` (transisi status ilegal)
     - `KRSLockError(KRSError)`: `status_code = 409` (status terkunci atau konflik versi optimis)
     - Pertahankan `KRSStatusError` sebagai turunan/alias kompatibel `KRSLockError` (`status_code = 409`) agar tes Minggu 5 tetap lulus.
  2. Daftarkan SATU exception handler global di `app/main.py`:
     `@app.exception_handler(KRSError)` yang mengembalikan `JSONResponse(status_code=exc.status_code, content={"detail": str(exc)})`.
  3. Sederhanakan `app/routers/krs.py`: hapus `_handle_krs_error()` manual karena sudah ditangani secara polimorfik oleh handler global di `app/main.py`.
  4. Pastikan lapisan service tetap TIDAK mengenal FastAPI maupun `HTTPException`.

  Format output: kode per file, lalu jalankan/cek bahwa tes lama tetap kompatibel.
  ```
- **Output ringkas:**
  1. Modul baru [app/services/krs_exceptions.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_exceptions.py): mendefinisikan 8 kelas exception polimorfik murni Python (`KRSError`, `KRSValidationError`, `ForbiddenError`, `KRSNotFoundError`, `CourseNotFoundError`, `TransitionError`, `KRSLockError`, `KRSStatusError(KRSLockError)`) masing-masing dengan atribut `status_code` tanpa impor FastAPI/`HTTPException` maupun modul internal lain.
  2. Penyatuan `TransitionError` pada [app/models/krs.py](file:///home/zainun/git/istn/sevima-mini/app/models/krs.py) dengan mengimpor langsung dari `app.services.krs_exceptions`, re-export kompatibel di [app/services/krs_manager.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_manager.py), serta lazy `__getattr__` pada [app/services/__init__.py](file:///home/zainun/git/istn/sevima-mini/app/services/__init__.py) untuk mencegah *circular import* antara `app.models.krs` dan `app.services.krs_manager`.
  3. Pendaftaran satu handler global `@app.exception_handler(KRSError)` di [app/main.py](file:///home/zainun/git/istn/sevima-mini/app/main.py) yang menerjemahkan setiap turunan `KRSError` ke `JSONResponse(status_code=exc.status_code, content={"detail": str(exc)})`.
  4. Penyederhanaan [app/routers/krs.py](file:///home/zainun/git/istn/sevima-mini/app/routers/krs.py): menghapus `_handle_krs_error()` dan seluruh blok `try/except KRSError` sehingga router murni mendelegasikan request ke `KRSManager`.
  5. **Verifikasi Kompatibilitas:**
     - `pytest -v tests/test_krs_manager.py tests/test_api_krs.py`: **21/21 passed**.
     - `pytest -q` (seluruh suite proyek): **114/114 passed**.
     - Verifikasi AST bebas FastAPI/`HTTPException` di seluruh `app/services/krs_*.py`, uji urutan impor bebas *circular import*, dan uji polimorfisme `krs_exception_handler` untuk ke-8 subclass lulus 100%.
- **Keputusan Arsitektur Utama:**
  1. **Polymorphic Exception Dispatch (Open/Closed Principle):** Penambahan domain exception baru di modul KRS cukup mewarisi `KRSError` dan menentukan `status_code`; `app/routers/krs.py` dan `app/main.py` tidak perlu diubah lagi.
  2. **Unified `TransitionError` Tanpa Circular Import:** Menyatukan `TransitionError` di `krs_exceptions.py` (diimpor oleh `models/krs.py`) dengan *lazy package export* di `app/services/__init__.py` menjamin `TransitionError` yang dilempar dari model `KRS.transition()` otomatis tertangkap oleh `@app.exception_handler(KRSError)` sebagai HTTP `409`.
- **Commit terkait:** `4957817` - `refactor(krs): add polymorphic KRS exception hierarchy, global handler, and thin router [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Definisi `TransitionError` yang terpisah antara `app/models/krs.py` dan `app/services/krs_exceptions.py` akan menyebabkan `TransitionError` dari `KRS.transition()` gagal ditangkap `@app.exception_handler(KRSError)`, sementara impor lintas paket `app.models.krs -> app.services.krs_exceptions` sempat berisiko memicu *circular import* lewat eager import di `app/services/__init__.py`.
- **Plan:** Memusatkan seluruh hierarki exception di `app/services/krs_exceptions.py` tanpa dependensi eksternal, menerapkan *lazy export* via `__getattr__` di `app/services/__init__.py`, mere-export di `krs_manager.py`, mendaftarkan handler global tunggal di `app/main.py`, dan menghapus `_handle_krs_error()` di router.
- **Act:** Menerapkan perubahan pada 6 berkas, menjalankan uji urutan impor terisolasi, pemeriksaan AST, verifikasi polimorfisme handler, serta menjalankan `tests/test_krs_manager.py`, `tests/test_api_krs.py` (21 passed), dan seluruh suite pytest (114 passed).
- **Reflect:** Memindahkan pemetaan status HTTP ke atribut `status_code` pada domain exception + satu handler global menghilangkan boilerplate `try/except` dan `isinstance` berantai di router secara bersih, sembari menjaga lapisan service 100% terisolasi dari FastAPI.

---

### Prompt #3 (versi: V3 - Implementasi Workflow `submit_krs`, `approve_krs`, `revise_krs` & Optimistic Locking pada `KRSManager`)
- **Tanggal / alat AI:** 20 Desember 2026 / Antigravity (Gemini)
- **Tujuan:** Melengkapi `KRSManager` di `app/services/krs_manager.py` dengan metode workflow `submit_krs`, `approve_krs`, dan `revise_krs`, memperbarui `add_course`/`remove_course` agar menaikkan `krs.version` via `diubah_pada` serta menangani `StaleDataError` → `KRSLockError`, menegakkan otorisasi dua lapis (peran + kepemilikan) dan transaksi tunggal atomik (status + `KRSLog` + `Notifikasi`), tanpa assignment `krs.status = ...` di luar `krs.transition(...)`.
- **Prompt:**
  ```text
  Konteks:
  Melanjutkan `app/services/krs_manager.py` pada proyek SEVIMA Mini dengan model `KRS` (sudah punya `cek_transisi`, `transition`, `version`, `diubah_pada`, `submitted_at`, `approved_at`, `catatan_revisi`), `KRSLog`, `Notifikasi`, dan hierarki exception (`KRSError`, `TransitionError`, `KRSLockError`, `ForbiddenError`).

  Tugas:
  Perbarui `KRSManager` di `app/services/krs_manager.py`:
  1. Perbarui `add_course` dan `remove_course`:
     - Gunakan `KRSLockError` saat status bukan `DRAFT`/`REVISION` (pesan bahasa Indonesia yang menjelaskan apa yang salah dan apa yang harus dilakukan).
     - Sentuh `krs.diubah_pada = datetime.now(timezone.utc)` setiap kali baris `krs_detail` ditambah atau dihapus, supaya SQLAlchemy menaikkan `krs.version` (mencegah layar basi saat dosen membuka halaman KRS).
     - Tangkap `StaleDataError` dari SQLAlchemy -> rollback -> lempar `KRSLockError("KRS berubah oleh transaksi lain; silakan muat ulang dan coba lagi.")`.
  2. Tambahkan `submit_krs(self, nim: str, semester: str, requester_nim: str | None = None) -> KRS`:
     - Lapis kepemilikan: jika `requester_nim` diberikan dan `requester_nim != nim` -> raise `ForbiddenError`.
     - Ambil dan kunci baris KRS memakai `_krs_terkunci` (`with_for_update`), periksa status SETELAH kunci didapat.
     - Panggil `krs.cek_transisi(KRSStatus.SUBMITTED, "mahasiswa")` LEBIH DULU sebelum validasi mahal.
     - Tolak KRS kosong (`len(krs.details) == 0`) dengan `KRSValidationError` yang jelas.
     - Jalankan `validate_krs` (mode collect-all); jika ada error, lempar `KRSValidationError` yang memuat SEMUA kesalahan sekaligus.
     - Jalankan `krs.transition(KRSStatus.SUBMITTED, "mahasiswa")`, catat `krs.submitted_at = datetime.now(timezone.utc)`, `krs.diubah_pada`, tambahkan baris `KRSLog`, lalu `commit()` SEKALI di akhir.
  3. Tambahkan `approve_krs(self, nim: str, semester: str, dosen_pa_id: str, version: int) -> KRS`:
     - Kunci baris KRS (`with_for_update`) dalam blok `try ... except Exception: self.db.rollback(); raise`.
     - Cek kepemilikan (Lapis 2): `krs.dosen_pa` harus terisi dan sama dengan `dosen_pa_id`; jika tidak -> raise `ForbiddenError("Anda bukan dosen PA mahasiswa ini; hanya dosen PA yang terdaftar yang dapat menyetujui KRS.")`.
     - Cek versi optimis: jika `krs.version != version` -> raise `KRSLockError("KRS telah berubah sejak halaman dibuka; silakan muat ulang sebelum menyetujui.")`.
     - Panggil `krs.transition(KRSStatus.APPROVED, "dosen_pa")` (Lapis 1: peran + status).
     - Catat `krs.approved_at = datetime.now(timezone.utc)` dan `krs.diubah_pada`.
     - Tambahkan baris `KRSLog(krs_id=krs.id, aksi="approve", oleh=dosen_pa_id)` dan baris `Notifikasi(nim=nim, pesan=...)` (JANGAN mengirim email di dalam transaksi).
     - `commit()` SEKALI di akhir. Jika terjadi error apa pun (termasuk `ForbiddenError` atau gagal simpan log), lakukan `rollback()` dan lempar ulang error (tangkap `StaleDataError` -> `KRSLockError`).
  4. Tambahkan `revise_krs(self, nim: str, semester: str, dosen_pa_id: str, catatan: str, version: int | None = None) -> KRS`:
     - Mirip `approve_krs`: kunci KRS -> cek kepemilikan `dosen_pa_id` (403) -> cek `version` jika diberikan (409) -> pastikan `catatan` tidak kosong/whitespace (400) -> `krs.transition(KRSStatus.REVISION, "dosen_pa")` -> simpan `krs.catatan_revisi`, `krs.diubah_pada`, `KRSLog`, dan `Notifikasi` -> commit sekali di akhir + rollback jika gagal.
  5. Larangan keras: TIDAK BOLEH ada `krs.status = ...` di mana pun di `KRSManager`; semua perubahan status wajib lewat `krs.transition(...)`.

  Di akhir, jelaskan singkat: apa yang terjadi jika (a) dosen lain menekan approve, (b) mahasiswa submit dua kali, dan (c) penyimpanan `KRSLog` gagal di tengah transaksi.
  ```
- **Output ringkas:**
  1. Pembaruan [app/services/krs_exceptions.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_exceptions.py): menjadikan `KRSStatusError = KRSLockError` (alias kompatibel `status_code=409`) agar `KRSLockError` yang dilempar `KRSManager` tetap 100% kompatibel dengan seluruh tes Minggu 5 yang menangkap `KRSStatusError`.
  2. Pembaruan [app/services/krs_manager.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_manager.py):
     - `add_course()` & `remove_course()`: memakai `KRSLockError` dengan pesan kontekstual per status, menyentuh `krs.diubah_pada` (+ `flag_modified`) agar `krs.version` naik deterministik di setiap mutasi detail, dan menerjemahkan `StaleDataError` → `KRSLockError`.
     - `submit_krs()`: validasi kepemilikan `requester_nim`, lock KRS via `_krs_terkunci`, fail-fast `krs.cek_transisi()` sebelum `validate_krs()` mode collect-all (dengan `current_read=True` saat dipanggil dari `submit_krs`), penolakan KRS kosong, mutasi via `krs.transition()`, catat `submitted_at`, `diubah_pada`, dan `KRSLog(aksi="submit")`, lalu `commit()` tunggal.
     - `approve_krs()`: lock KRS → cek kepemilikan `dosen_pa_id` (`ForbiddenError` 403) → cek `version` (`KRSLockError` 409) → `krs.transition(KRSStatus.APPROVED, "dosen_pa")` → `approved_at`, `diubah_pada`, `KRSLog`, dan `Notifikasi` → `commit()` tunggal + `rollback()` penuh saat gagal.
     - `revise_krs()`: lock KRS → cek kepemilikan `dosen_pa_id` (403) → cek `version` opsional (409) → validasi `catatan` non-kosong (400) → `krs.transition(KRSStatus.REVISION, "dosen_pa")` → `catatan_revisi`, `diubah_pada`, `KRSLog`, dan `Notifikasi` → `commit()` tunggal + `rollback()` penuh saat gagal.
  3. Pembaruan tes arsitektur pada [tests/test_krs_manager.py](file:///home/zainun/git/istn/sevima-mini/tests/test_krs_manager.py) (`test_krs_manager_bebas_fastapi_dan_tidak_ubah_status_langsung`) yang memverifikasi via AST bahwa `app/services/krs_manager.py` bebas FastAPI/`HTTPException` dan tidak memiliki satu pun assignment langsung ke `.status`.
  4. **Verifikasi:** 15 skenario workflow end-to-end (termasuk kenaikan `version`, `StaleDataError`, *fail-fast* submit ganda, dosen salah, versi basi, catatan kosong, dan simulasi kegagalan simpan `KRSLog` yang melakukan rollback atomik) lulus 100%, serta seluruh **114/114 tes pytest** lulus.
- **Keputusan Arsitektur Utama:**
  1. **Touch `diubah_pada` + `flag_modified` pada Mutasi Anak (`krs_detail`):** Karena penambahan/penghapusan baris `krs_detail` tidak otomatis menandai objek induk `KRS` sebagai dirty di SQLAlchemy, pembaruan eksplisit `krs.diubah_pada` (+ `flag_modified`) memastikan `krs.version` selalu bertambah sehingga dosen PA dengan tampilan basi terdeteksi saat menekan approve.
  2. **Alias `KRSStatusError = KRSLockError`:** Menjaga backward compatibility penuh dengan tes Minggu 5 sekaligus konsisten melempar `KRSLockError` di seluruh lapisan service Minggu 6.
- **Commit terkait:** `f1a0016` - `feat(krs): implement submit_krs, approve_krs, revise_krs workflow and optimistic locking in KRSManager [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Saat `KRSStatusError` dijadikan subclass dari `KRSLockError`, melempar `KRSLockError` dari `KRSManager` akan mematahkan tes Minggu 5 yang memakai `pytest.raises(KRSStatusError)`; selain itu, `krs_detail` yang berubah tanpa menyentuh kolom `krs` tidak akan memicu `version_id_col` pada tabel `krs`.
- **Plan:** Mengubah `KRSStatusError` menjadi alias langsung `KRSLockError`, menambahkan helper `_sentuh_versi_krs()` dengan `flag_modified`, menerapkan transaksi tunggal untuk `submit_krs`/`approve_krs`/`revise_krs` dengan `krs.transition()`, serta menambahkan cek AST anti-assignment `.status`.
- **Act:** Mengimplementasikan perubahan pada `krs_exceptions.py`, `krs_manager.py`, dan tes arsitektur di `test_krs_manager.py`, lalu memverifikasi 15 skenario workflow + 114/114 tes pytest.
- **Reflect:** Menggabungkan *pessimistic row locking* (`SELECT ... FOR UPDATE`), *optimistic version check* (`version_id_col` + parameter `version`), dan transaksi tunggal atomik (status + log + notifikasi tanpa I/O eksternal) melindungi workflow persetujuan KRS dari *race condition*, *stale approval*, dan data audit parsial.

---

### Prompt #4 (versi: V4 - Skema Workflow KRS, 3 Endpoint POST Tipis `/submit`, `/approve`, `/revise`, Dokumentasi OpenAPI & Verifikasi 12 Skenario Live)
- **Tanggal / alat AI:** 20 Desember 2026 / Antigravity (Gemini)
- **Tujuan:** Memperbarui skema Pydantic v2 di `app/schemas/krs.py` (`KRSOut` + `SubmitKRSRequest`, `ApproveKRSRequest`, `ReviseKRSRequest`), menambahkan 3 endpoint POST tipis di `app/routers/krs.py` (`/submit`, `/approve`, `/revise`) lengkap dengan dokumentasi OpenAPI/Swagger berbahasa Indonesia untuk respons `400`/`403`/`404`/`409`, serta memverifikasi seluruh 12 skenario workflow berurutan terhadap server live FastAPI + MySQL.
- **Prompt:**
  ```text
  Konteks:
  Melanjutkan `app/schemas/krs.py` dan `app/routers/krs.py` pada proyek SEVIMA Mini.
  Exception handler global untuk `KRSError` (400/403/404/409) sudah terpasang di `app/main.py`.

  Tugas:
  1. Perbarui `app/schemas/krs.py`:
     - Tambahkan field `version`, `submitted_at`, `approved_at`, `diubah_pada`, dan `catatan_revisi` pada `KRSOut`.
     - Tambahkan skema request:
       * `SubmitKRSRequest` (opsional `requester_nim: Optional[str] = None` untuk simulasi kepemilikan sementara sebelum modul login).
       * `ApproveKRSRequest` (`dosen_pa_id: str`, `version: int >= 1`).
       * `ReviseKRSRequest` (`dosen_pa_id: str`, `catatan: str` minimal 3 karakter non-whitespace, `version: Optional[int] = None`).
  2. Tambahkan 3 endpoint POST pada router tipis `app/routers/krs.py` (prefix `/api/krs`):
     - `POST /{nim}/{semester}/submit` -> memanggil `KRSManager(db).submit_krs(...)`, return `KRSOut`.
     - `POST /{nim}/{semester}/approve` -> memanggil `KRSManager(db).approve_krs(...)`, return `KRSOut`.
     - `POST /{nim}/{semester}/revise` -> memanggil `KRSManager(db).revise_krs(...)`, return `KRSOut`.
  3. Lengkapi dokumentasi OpenAPI/Swagger (`summary`, `description`, dan `responses` untuk 400, 403, 404, 409) dengan pesan error berbahasa Indonesia yang jelas (apa yang salah dan apa yang harus dilakukan).
  4. Pastikan router tetap 100% tipis tanpa logika bisnis.
  ```
- **Output ringkas:**
  1. Pembaruan [app/schemas/krs.py](file:///home/zainun/git/istn/sevima-mini/app/schemas/krs.py) dan ekspor pada [app/schemas/__init__.py](file:///home/zainun/git/istn/sevima-mini/app/schemas/__init__.py):
     - Penambahan field `version`, `submitted_at`, `approved_at`, `diubah_pada`, dan `catatan_revisi` pada `KRSOut`.
     - Penambahan `SubmitKRSRequest` (`requester_nim: Optional[str] = None`), `ApproveKRSRequest` (`dosen_pa_id: str`, `version: int >= 1`), dan `ReviseKRSRequest` (`dosen_pa_id: str`, `catatan: str` trim whitespace + `min_length=3`, `version: Optional[int] = None` dengan `ge=1`).
  2. Pembaruan [app/routers/krs.py](file:///home/zainun/git/istn/sevima-mini/app/routers/krs.py):
     - Penambahan 3 endpoint tipis tanpa logika bisnis maupun `try/except`: `POST /api/krs/{nim}/{semester}/submit` (dengan `Body(default_factory=SubmitKRSRequest)` agar body opsional `{}` maupun kosong sama-sama valid), `POST /api/krs/{nim}/{semester}/approve`, dan `POST /api/krs/{nim}/{semester}/revise`.
     - Dokumentasi OpenAPI/Swagger lengkap (`summary`, `description`, dan `responses` `400`/`403`/`404`/`409`) dengan pesan error berbahasa Indonesia yang menjelaskan kesalahan dan tindakan perbaikannya.
  3. **Verifikasi Menyeluruh:**
     - Pengujian 14 cek `TestClient` + verifikasi skema `/openapi.json` (status `200`/`400`/`403`/`404`/`409` lengkap, tanpa `422`) lulus 100%, serta seluruh **114/114 tes pytest** lulus.
     - Eksekusi **12 skenario workflow berurutan** langsung ke server live `uvicorn` (`127.0.0.1:8000`) + MySQL aktif untuk NIM `20260010001` semester `20251` (`dosen_pa="DOSEN001"`): seluruh 12 skenario sesuai (termasuk 4 baris `krs_log` berurutan `submit → revise → submit → approve` dan 2 baris `notifikasi` tersimpan di MySQL), serta penetapan `dosen_pa="DOSEN001"` untuk data uji NIM `20260010002`.
- **Keputusan Arsitektur Utama:**
  1. **Zero-Logic Thin Router + Global Polymorphic Handler:** Ketiga endpoint baru masing-masing hanya berisi satu baris delegasi `return KRSManager(db).*`, karena seluruh translasi error `400`/`403`/`404`/`409` otomatis ditangani `@app.exception_handler(KRSError)` di `app/main.py`.
  2. **Trim-Before-Validate pada `ReviseKRSRequest.catatan`:** Validator `mode="before"` menghapus spasi sebelum pengecekan `min_length=3` sehingga input whitespace seperti `"   "` ditolak sejak lapisan Pydantic (`400 Bad Request`) sebelum membuka transaksi database.
- **Commit terkait:** `54ae67b` - `feat(krs): add workflow request/response schemas and submit/approve/revise endpoints [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Saat pengujian manual di Swagger UI untuk NIM `20260010002`, terungkap dua hal operasional praktis: (1) contoh default `requester_nim` pada `SubmitKRSRequest` (`"20240010001"`) memicu `403` jika tombol Execute ditekan tanpa menyesuaikan atau mengosongkan body menjadi `{}`; (2) baris KRS lama di MySQL hasil uji konkurensi Minggu 5 belum memiliki `dosen_pa` sehingga perlu di-assign (`DOSEN001`) sebelum menguji endpoint `approve`/`revise`.
- **Plan:** Menyelesaikan skema Pydantic v2 dan 3 endpoint tipis dengan dokumentasi OpenAPI lengkap, menjalankan pengujian otomatis (`TestClient` + `pytest`) dan seluruh 12 skenario berurutan terhadap server live MySQL, lalu menetapkan `dosen_pa="DOSEN001"` untuk data uji yang dibutuhkan.
- **Act:** Memperbarui `app/schemas/krs.py`, `app/schemas/__init__.py`, dan `app/routers/krs.py`, memverifikasi 114/114 tes pytest serta 12/12 skenario live terhadap MySQL (termasuk verifikasi isi `krs_log` dan `notifikasi`), lalu membuat commit dan mencatatnya di log AI.
- **Reflect:** Pengujian berurutan langsung terhadap server live dan MySQL (bukan hanya unit test) memastikan seluruh kontrak API, pesan error, kenaikan `version`, dan pencatatan audit `krs_log`/`notifikasi` bekerja konsisten end-to-end.

---

### Prompt #5 (versi: V5 - Suite Pengujian Workflow KRS, Rollback Atomicity, Optimistic Locking & API FastAPI)
- **Tanggal / alat AI:** 20 Desember 2026 / Antigravity (Gemini)
- **Tujuan:** Membuat suite pengujian lengkap `tests/test_krs_workflow.py` (pola Arrange-Act-Assert) yang mencakup 2 tes berbasis contoh wajib (prasyarat Kalkulus 2 → Kalkulus 1 dan bentrok Senin pagi), integration test `KRSManager` + database (termasuk rollback atomicity pada kegagalan simpan `KRSLog`/`Notifikasi` dan optimistic lock layar basi), serta API test FastAPI (`403` dosen lain, `409` skip state/versi basi/edit saat terkunci).
- **Prompt:**
  ```text
  Konteks:
  Proyek SEVIMA Mini (pytest, fixture di `tests/conftest.py`, model di `app/models/krs.py`, service di `app/services/krs_manager.py`, API di `app/routers/krs.py`).

  Tugas:
  Buat file tes `tests/test_krs_workflow.py` (pola Arrange-Act-Assert, data dummy Budi & mata kuliah contoh):
  1. Dua tes berbasis contoh wajib dari dokumen tugas:
     - Menambah Kalkulus 2 (`MT201`) ke KRS mahasiswa yang belum lulus Kalkulus 1 (`MT101`) harus gagal; pastikan isi pesan error memuat `"Prasyarat tidak terpenuhi"` dan `"Kalkulus 1"`.
     - Dua mata kuliah di hari Senin pagi dengan jam bertumpuk harus ditolak sebagai bentrok; pastikan isi pesan error menyebut kedua nama mata kuliah.
  2. Integration test `KRSManager` + database test:
     - `submit_krs` pada KRS kosong -> ditolak (`KRSValidationError`).
     - `submit_krs` pada KRS valid -> status jadi `submitted`, `submitted_at` terisi, `KRSLog` tercatat.
     - `submit_krs` dua kali -> `TransitionError` (409) tanpa menjalankan ulang validasi.
     - `approve_krs` oleh dosen PA yang sah -> status `approved`, `approved_at`, `KRSLog`, dan `Notifikasi` semua tersimpan.
     - Test rollback atomicity: simulasikan kegagalan saat menyimpan `KRSLog` atau `Notifikasi` di tengah `approve_krs` (mis. monkeypatch `db.add` atau flush error) -> pastikan transaksi di-rollback penuh: status tetap `submitted`, `approved_at` tetap `None`, tidak ada `KRSLog` maupun `Notifikasi` parsial.
     - Test layar basi (optimistic lock): ambil `version`, ubah KRS (mis. tambah MK yang menaikkan `version` lewat `diubah_pada`), lalu panggil `approve_krs` dengan `version` lama -> harus raise `KRSLockError` (409).
     - `revise_krs` tanpa catatan -> ditolak; dengan catatan -> status `revision`, lalu mahasiswa bisa `add_course` dan `submit_krs` ulang (`revision -> submitted`).
  3. API test (TestClient FastAPI):
     - Approve oleh dosen lain -> HTTP 403.
     - Approve langsung dari `draft` -> HTTP 409.
     - Approve dengan `version` lama -> HTTP 409.
     - `add_course` / `remove_course` saat `submitted` atau `approved` -> HTTP 409.
  ```
- **Output ringkas:**
  1. Berkas pengujian baru [tests/test_krs_workflow.py](file:///home/zainun/git/istn/sevima-mini/tests/test_krs_workflow.py) berisi **15 test case** berpola Arrange-Act-Assert menggunakan fixture `db`, `client`, dan `prodi_ti` dari [tests/conftest.py](file:///home/zainun/git/istn/sevima-mini/tests/conftest.py):
     - 2 tes contoh wajib (`MT201` prasyarat `Kalkulus 1` & bentrok Senin pagi `Algoritma` vs `Pemrograman Dasar`).
     - 8 integration test `KRSManager` (termasuk parametrize rollback atomik untuk kegagalan simpan `KRSLog` maupun `Notifikasi`, fail-fast submit ganda via spy `validate_krs`, layar basi optimistic lock, serta alur penuh `revise -> add_course -> submit` ulang).
     - 5 API test `TestClient` (`403` dosen lain, `409` approve dari `draft`, `409` versi basi, serta `409` `POST`/`DELETE` MK saat status `submitted` dan `approved`).
  2. **Hasil Eksekusi:** `pytest -v tests/test_krs_workflow.py` **15/15 passed**, dan seluruh suite `pytest -q` **129/129 passed**.
- **Keputusan Arsitektur Utama:**
  1. **Parametrized Atomicity Test (`KRSLog` & `Notifikasi`):** Menguji kegagalan simpan pada kedua entitas audit (`KRSLog` dan `Notifikasi`) dengan `monkeypatch.setattr(db, "add", ...)` dilanjutkan `db.expire_all()` agar verifikasi rollback membaca kondisi riil di database, bukan cache sesi di memori.
- **Commit terkait:** `d527baf` - `test(krs): add Week 6 workflow, rollback atomicity, optimistic lock, and API tests [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Pengujian rollback atomik perlu melakukan `db.expire_all()` sebelum memeriksa status KRS di database agar objek yang sudah di-mutate di memori tidak mengelabui asersi, dan pengujian *fail-fast* submit ganda paling akurat diverifikasi dengan `patch.object(manager, "validate_krs")`.
- **Plan:** Menyusun 15 test case terstruktur dalam 3 bagian (contoh wajib, integration `KRSManager`, dan API `TestClient`), membersihkan impor tidak terpakai, lalu menjalankan seluruh suite pytest.
- **Act:** Membuat `tests/test_krs_workflow.py`, memverifikasi 15/15 tes workflow lulus dan 129/129 tes keseluruhan proyek lulus, lalu melakukan commit dan mencatatnya di log AI.
- **Reflect:** Suite 15 test case ini mengunci seluruh kontrak perilaku Minggu 6 (pesan error spesifik, transisi state machine, atomisitas rollback, optimistic lock, dan kode HTTP 403/409) sehingga aman dari regresi di iterasi berikutnya.

---

### Prompt #6 (versi: V6 - Property-Based Testing `SKSValidator` Asli dengan Hypothesis)
- **Tanggal / alat AI:** 20 Desember 2026 / Antigravity (Gemini)
- **Tujuan:** Membuat property-based test pertama di `tests/test_krs_properties.py` menggunakan `hypothesis` (`max_examples=1000`, `deadline=None`) yang menguji `SKSValidator` asli di memori tanpa database maupun fixture `function`-scoped, lengkap dengan dua asersi per langkah (invarian `<= MAX_SKS` dan validitas alasan penolakan `total_sebelum + sks > MAX_SKS`).
- **Prompt:**
  ```text
  Konteks:
  Melanjutkan proyek SEVIMA Mini dengan `SKSValidator`, `KRSContext`, dan `MAX_SKS = 24` di `app/services/krs_validators.py`. Paket `hypothesis` digunakan untuk property-based testing.

  Tugas:
  Buat file `tests/test_krs_properties.py` berisi property-based test pertama untuk `SKSValidator` ASLI (BUKAN tes yang cuma menjumlahkan list acak lalu assert <= 24, itu jebakan yang hanya menguji generator):
  - Strategi: `st.lists(st.integers(min_value=1, max_value=4), max_size=40)`.
  - Dekorator: `@settings(max_examples=1000, deadline=None)`.
  - Tanpa database & tanpa fixture pytest berlingkup `function`: buat objek `SimpleNamespace` / `FakeMataKuliah` di memori, lalu jalankan `SKSValidator()._check(KRSContext(...))` sambil mensimulasikan mahasiswa menambahkan mata kuliah satu per satu; jika `hasil.ok` maka masukkan ke list `diterima`.
  - Wajib memiliki DUA assert pada setiap langkah:
    1. Properti utama: `sum(m.sks for m in diterima) <= MAX_SKS`.
    2. Assert alasan penolakan: jika `not hasil.ok`, wajib `total_sebelum + sks > MAX_SKS` (mencegah validator rusak yang selalu menolak semua MK dianggap lulus).
  - Tambahkan komentar singkat menjelaskan mengapa tes Hypothesis ini tidak memakai database dan tidak memakai fixture `function`-scoped.
  ```
- **Output ringkas:**
  1. Berkas baru [tests/test_krs_properties.py](file:///home/zainun/git/istn/sevima-mini/tests/test_krs_properties.py) dengan `test_sks_validator_tidak_pernah_melampaui_batas_dan_tidak_menolak_sembarangan`:
     - Memakai strategi `st.lists(st.integers(min_value=1, max_value=4), max_size=40)` dan `@settings(max_examples=1000, deadline=None)`.
     - Membangun objek `SimpleNamespace` di memori (`db=None`) dan mengeksekusi `SKSValidator()._check(KRSContext(...))` secara inkremental per mata kuliah.
     - Menegakkan kedua asersi di setiap iterasi: `sum(m.sks for m in diterima) <= MAX_SKS` serta saat ditolak wajib `total_sebelum + sks > MAX_SKS`.
     - Dokumentasi modul menjelaskan alasan bebas database dan bebas fixture `function`-scoped (performa 1.000 contoh & menghindari `HealthCheck.function_scoped_fixture` / kebocoran state antar-contoh).
  2. **Hasil Eksekusi:** `pytest -v --hypothesis-show-statistics tests/test_krs_properties.py` lulus **1.000 passing, 0 failing** (~0–4 ms per contoh, total 4,22 detik).
- **Keputusan Arsitektur Utama:**
  1. **Dual-Assertion Property Testing (Soundness + Completeness):** Asersi kedua (`total_sebelum + sks > MAX_SKS` saat `not hasil.ok`) mencegah *vacuous pass* di mana validator rusak yang selalu menolak semua MK tetap terlihat memenuhi `sum <= MAX_SKS`.
- **Commit terkait:** `012bb33` - `test(krs): add Hypothesis property-based test for SKSValidator (1000 examples) [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Property-based test yang hanya menguji batas atas (`<= 24`) rentan lolos secara palsu jika implementasi validator terlalu ketat atau selalu menolak; di sisi lain, menghubungkan Hypothesis dengan fixture `db` berlingkup `function` akan memperlambat ribuan iterasi dan menyebabkan kebocoran state.
- **Plan:** Menguji kelas domain `SKSValidator` asli secara murni di memori memakai `SimpleNamespace` atas 1.000 urutan acak, dengan dua asersi komplementer (batas atas + validitas penolakan).
- **Act:** Membuat `tests/test_krs_properties.py`, memverifikasi 1.000 contoh Hypothesis dengan `--hypothesis-show-statistics`, lalu melakukan commit dan pencatatan log AI.
- **Reflect:** Isolasi logika domain dari database (yang sudah kita jaga sejak Minggu 5 pada `krs_validators.py`) langsung terbayar: 1.000 skenario acak terverifikasi penuh dalam ~4 detik tanpa setup DB.

---

### Prompt #7 (versi: V7 - Property-Based Testing `ConflictValidator` dengan Pemeriksa Slot-Menit Independen)
- **Tanggal / alat AI:** 20 Desember 2026 / Antigravity (Gemini)
- **Tujuan:** Menambahkan property-based test Hypothesis kedua pada `tests/test_krs_properties.py` untuk memverifikasi bahwa seluruh mata kuliah yang diterima oleh `ConflictValidator` bebas bentrok (memakai pemeriksa himpunan slot per menit independen berbasis interval half-open `[mulai_menit, selesai_menit)`, tanpa memanggil fungsi milik `ConflictValidator`) dan setiap penolakan wajib beralasan (beririsan minimal 1 menit).
- **Prompt:**
  ```text
  Konteks:
  Melanjutkan `tests/test_krs_properties.py` pada proyek SEVIMA Mini dengan `ConflictValidator` dan `KRSContext` di `app/services/krs_validators.py`.

  Tugas:
  Tambahkan property-based test Hypothesis kedua pada `tests/test_krs_properties.py` untuk memverifikasi properti: "seluruh mata kuliah yang DITERIMA oleh `ConflictValidator` tidak pernah saling bentrok":
  1. Strategi jadwal acak:
     - `hari` sengaja dibatasi hanya 3 hari (1..3 = Senin–Rabu) agar bentrok sering terjadi dan validator benar-benar teruji.
     - `jam_mulai` (mis. antara 07:00 hingga 17:00 dalam kelipatan 30 menit) dan `durasi` (mis. 60, 90, 120, 150, 180 menit) sehingga selalu `jam_mulai < jam_selesai`.
     - `@settings(max_examples=500, deadline=None)` (atau 1000).
  2. PENTING — Pemeriksa independen:
     - JANGAN memanggil fungsi bentrok milik `ConflictValidator` di dalam assert (karena akan menyalin bug yang sama).
     - Tulis fungsi pemeriksa terpisah yang mengubah tiap mata kuliah menjadi himpunan slot waktu per menit (atau per blok 1 menit `[mulai_menit, selesai_menit)` — half-open interval agar selaras dengan keputusan desain bersambung `<` bukan `<=`): `slot(mk) = {(mk.hari, m) for m in range(mulai_menit, selesai_menit)}`.
     - Verifikasi properti: `sum(len(s) for s in slots) == len(set().union(*slots))` (tidak ada 1 menit pun yang bertumpuk di hari yang sama).
     - Tambahkan juga assert kedua: jika `ConflictValidator` menolak satu MK baru, maka himpunan `slot(mk_baru)` HARUS beririsan (`not slot(mk_baru).isdisjoint(gabungan_slot)`) dengan MK yang sudah diterima (penolakan harus beralasan).
  ```
- **Output ringkas:**
  1. Pembaruan [tests/test_krs_properties.py](file:///home/zainun/git/istn/sevima-mini/tests/test_krs_properties.py):
     - Strategi `_JADWAL_STRATEGY`: `hari` 1..3 (Senin–Rabu), `jam_mulai` 07:00–17:00 kelipatan 30 menit, `durasi` `{60, 90, 120, 150, 180}` menit (`jam_mulai < jam_selesai <= 20:00`).
     - Pemeriksa independen `_slot_waktu(mk)` yang mengonversi jadwal ke `{(mk.hari, m) for m in range(mulai_menit, selesai_menit)}` (half-open interval) tanpa menyentuh fungsi internal `ConflictValidator`.
     - `test_conflict_validator_mk_diterima_bebas_bentrok_dan_penolakan_beralasan` (`max_examples=1000, deadline=None`) menegakkan dua asersi per langkah: `sum(len(s) for s in slots) == len(set().union(*slots))` serta saat ditolak wajib `not slot_baru.isdisjoint(gabungan_slot)`.
  2. **Hasil Eksekusi:** `pytest -v --hypothesis-show-statistics tests/test_krs_properties.py` lulus **2 passed** (`1000 passing, 0 failing` untuk `SKSValidator` dan `1000 passing, 0 failing` untuk `ConflictValidator` dalam 7,89 detik).
- **Keputusan Arsitektur Utama:**
  1. **Independent Oracle Testing (Half-Open Minute Sets):** Menggunakan model matematika yang sepenuhnya berbeda (himpunan diskret menit `[mulai, selesai)`) sebagai *oracle* independen memastikan uji properti benar-benar memvalidasi rumus irisan interval `mulai_1 < selesai_2 and mulai_2 < selesai_1` (termasuk kasus tepi jadwal bersambung) tanpa risiko *shared-bug tautology*.
- **Commit terkait:** `3ade8b2` - `test(krs): add Hypothesis property-based test for ConflictValidator with independent minute-slot checker [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Membatasi rentang `hari` hanya 1..3 dan `jam_mulai` kelipatan 30 menit secara efektif meningkatkan kepadatan bentrok dan kasus batas bersambung persis (mis. 10:30–10:30) dalam contoh acak Hypothesis.
- **Plan:** Membangun pemeriksa independen `_slot_waktu()` berbasis interval half-open 1 menit lalu memverifikasi baik ketiadaan tumpang tindih pada MK diterima maupun keberadaan irisan pada MK ditolak selama 1.000 contoh.
- **Act:** Menambahkan strategi `_JADWAL_STRATEGY`, `_slot_waktu()`, dan `test_conflict_validator_mk_diterima_bebas_bentrok_dan_penolakan_beralasan` di `tests/test_krs_properties.py`, menjalankan pytest dengan `--hypothesis-show-statistics`, lalu melakukan commit dan mencatatnya di log AI.
- **Reflect:** Memverifikasi validator lewat *independent oracle* berbasis himpunan menit memberikan jaminan kebenaran matematis yang jauh lebih kuat dibandingkan sekadar beberapa *example-based test* statis.

---

### Prompt #8 (versi: V8 - Unit Test State Machine KRS Menyeluruh 32 Kombinasi & Aktor Asing Tanpa Database)
- **Tanggal / alat AI:** 20 Desember 2026 / Antigravity (Gemini)
- **Tujuan:** Membuat unit test murni tanpa database di `tests/test_krs_state_machine.py` memakai `itertools.product` untuk menguji seluruh 32 kombinasi `(asal, aktor, tujuan)` (4 sah ditulis manual tanpa impor `TRANSISI` + 28 ilegal) serta aktor tak dikenal (`"admin"`, `"tamu"`, `""`).
- **Prompt:**
  ```text
  Konteks:
  State machine KRS di `app/models/krs.py` (`KRSStatus`, `KRS.cek_transisi`, `KRS.transition`, `TransitionError`).

  Tugas:
  Buat file `tests/test_krs_state_machine.py` (unit test murni tanpa database):
  1. Gunakan `itertools.product(list(KRSStatus), ["mahasiswa", "dosen_pa"], list(KRSStatus))` untuk menghasilkan seluruh 4 x 4 x 2 = 32 kombinasi `(asal, aktor, tujuan)`.
  2. Tulis MANUAL 4 transisi yang sah langsung dari spesifikasi dokumen tugas (DILARANG mengimpor `TRANSISI` dari `app/models/krs.py` agar tes tidak sirkular):
     - (DRAFT, "mahasiswa", SUBMITTED)
     - (SUBMITTED, "dosen_pa", APPROVED)
     - (SUBMITTED, "dosen_pa", REVISION)
     - (REVISION, "mahasiswa", SUBMITTED)
  3. Dengan `@pytest.mark.parametrize`:
     - Uji 4 transisi sah -> status berubah sesuai target.
     - Uji seluruh 28 kombinasi transisi ilegal -> wajib melempar `TransitionError` dengan pesan yang menyebut status asal & tujuan, DAN `krs.status` TIDAK berubah.
  4. Uji juga bahwa aktor tak dikenal (mis. `"admin"` atau `"tamu"`) selalu ditolak `TransitionError`.
  ```
- **Output ringkas:**
  1. Berkas baru [tests/test_krs_state_machine.py](file:///home/zainun/git/istn/sevima-mini/tests/test_krs_state_machine.py) tanpa database dan tanpa mengimpor `TRANSISI` dari `app/models/krs.py`:
     - `test_jumlah_kombinasi_state_machine_lengkap` (1 tes: memverifikasi `32 = 4 sah + 28 ilegal`).
     - `test_transisi_sah_mengubah_status_sesuai_target` (4 tes: `cek_transisi()` bebas mutasi, `transition()` mengubah `krs.status` sesuai target).
     - `test_transisi_ilegal_raise_transition_error_dan_status_tidak_berubah` (28 tes: `TransitionError` dengan `status_code=409`, pesan menyebut `asal` & `tujuan`, dan `krs.status` tetap `asal`).
     - `test_aktor_tak_dikenal_selalu_ditolak_transition_error` (48 tes: aktor `"admin"`, `"tamu"`, `""` pada seluruh 16 pasangan `(asal, tujuan)` ditolak `TransitionError` tanpa mutasi).
  2. **Hasil Eksekusi:** `pytest -v tests/test_krs_state_machine.py` lulus **81 passed in 1.00s**.
- **Keputusan Arsitektur Utama:**
  1. **Non-Circular Exhaustive Matrix Testing:** Menuliskan 4 transisi sah secara manual dari spesifikasi dan mengevaluasi seluruh produk Kartesius 32 kombinasi (+ 48 kombinasi aktor asing) menjamin jika ada salah ketik pada `TRANSISI` di produksi, tes akan langsung gagal tanpa menyalin bug yang sama.
- **Commit terkait:** `41bdac9` - `test(krs): add exhaustive 32-combination state machine unit tests without DB [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Mengimpor dictionary `TRANSISI` ke dalam file tes akan membuat tes hanya memverifikasi kode terhadap dirinya sendiri (*circular test*).
- **Plan:** Mendefinisikan `TRANSISI_SAH` secara manual dari spesifikasi dan memanfaatkan `itertools.product` + `@pytest.mark.parametrize` dengan ID tes deskriptif (`asal--aktor-->tujuan`) untuk menutup 100% ruang transisi plus aktor tak dikenal.
- **Act:** Membuat `tests/test_krs_state_machine.py`, memverifikasi 81/81 unit test lulus dalam 1 detik, lalu membuat commit dan mencatatnya di log AI.
- **Reflect:** Pengujian matriks exhaustif pada objek domain murni di memori memberi cakupan 100% atas state machine dalam 1 detik tanpa biaya setup basis data.

---

### Prompt #9 (versi: V9 - Audit Kritis 12 Butir Implementasi Minggu 6 & Perbaikan Menyeluruh)
- **Tanggal / alat AI:** 20 Desember 2026 / Antigravity (Gemini)
- **Tujuan:** Melakukan audit kritis 12 butir risiko atas seluruh implementasi Minggu 6 (`app/models/krs.py`, migrasi `0005`, `krs_exceptions.py`, `krs_manager.py`, `schemas/krs.py`, `routers/krs.py`, `main.py`, serta seluruh file tes Minggu 6), kemudian memperbaiki seluruh temuan yang dapat ditangani di kode beserta penambahan tes regresi keras.
- **Prompt:**
  ```text
  Tinjau seluruh implementasi Minggu 6 pada proyek SEVIMA Mini (`app/models/krs.py`, migrasi Alembic `0005`, `app/services/krs_exceptions.py`, `app/services/krs_manager.py`, `app/schemas/krs.py`, `app/routers/krs.py`, `app/main.py`, dan semua file tes Minggu 6).

  Sebutkan kelemahan terbesar, diurutkan dari yang paling berisiko. Periksa khusus 12 hal berikut:
  1. Transisi ilegal yang terlewat (terutama `draft -> approved` dan `revision -> approved`).
  2. Approve/revise oleh dosen yang BUKAN `krs.dosen_pa` mahasiswa tersebut.
  3. KRS kosong bisa di-submit.
  4. Ada kode yang mengubah `krs.status = ...` secara langsung melewati `krs.transition()`.
  5. Notifikasi/email dikirim di tengah transaksi (bukan simpan baris DB).
  6. Posisi `commit()` / `rollback()` salah tempat (mis. `ForbiddenError` tidak rollback).
  7. Ada method mutasi KRS (`add_course`, `remove_course`, `submit_krs`, `approve_krs`, `revise_krs`) yang tidak mengunci baris KRS (`with_for_update`), atau memeriksa status SEBELUM kunci didapat.
  8. `krs.version` tidak naik saat `krs_detail` ditambah/dihapus.
  9. `StaleDataError` tidak diterjemahkan menjadi `KRSLockError` (409).
  10. Property-based test Hypothesis hanya menguji generator atau lupa assert kedua (penolakan harus beralasan).
  11. Pemeriksa bentrok pada Hypothesis menyalin logika `ConflictValidator` (tidak independen).
  12. Perbedaan perilaku locking antara SQLite dan MySQL.

  [Dilanjutkan instruksi pengguna:]
  kamu fix kemudian kamu commit dan buatkan ai-usage-log
  ```
- **Output ringkas:**
  1. **Guard Mutasi Status di Level Model** ([app/models/krs.py](file:///home/zainun/git/istn/sevima-mini/app/models/krs.py)):
     - Menambahkan `@validates("status")` (`_guard_status_mutation`) dengan flag internal `_in_transition` pada `KRS.transition()` sehingga segala upaya mutasi langsung `krs.status = ...` di luar `transition()` otomatis melempar `TransitionError` pada level objek Python/ORM.
     - Menyelaraskan 2 tes lama Minggu 5 ([tests/test_krs_manager.py](file:///home/zainun/git/istn/sevima-mini/tests/test_krs_manager.py) & [tests/test_api_krs.py](file:///home/zainun/git/istn/sevima-mini/tests/test_api_krs.py)) agar mengubah status lewat `krs.transition(...)`.
  2. **Perbaikan Locking, Rollback, Thread-Safety, & Urutan Cek di `KRSManager`** ([app/services/krs_manager.py](file:///home/zainun/git/istn/sevima-mini/app/services/krs_manager.py)):
     - Memindahkan `_krs_terkunci()` ke dalam blok `try:` pada `_add_course_once` dan `_remove_course_once` agar kegagalan apa pun (termasuk `KRSNotFoundError`) selalu melakukan `self.db.rollback()`.
     - Menambahkan `.with_for_update()` pada query `select(KRSDetail)` di `_remove_course_once` untuk mencegah *stale MVCC snapshot* di MySQL InnoDB `REPEATABLE READ`.
     - Mengganti state mutable instance `self._use_current_read_on_validate` dengan `ContextVar` `_PRELOADED_SUBMIT_COURSES` agar 100% *thread-safe*, bebas *stale snapshot*, dan menghilangkan query ulang `calon_mahasiswa`/`krs`/`krs_detail` saat `submit_krs` memanggil `validate_krs()`.
     - Memeriksa `krs.cek_transisi(...)` sebelum pengecekan `krs.version != version` pada `approve_krs` dan `revise_krs` agar transisi ilegal selalu dilaporkan dengan `TransitionError` yang jelas.
  3. **Penyelarasan Skema & Pesan Validasi Global** ([app/schemas/krs.py](file:///home/zainun/git/istn/sevima-mini/app/schemas/krs.py), [app/main.py](file:///home/zainun/git/istn/sevima-mini/app/main.py), [app/routers/krs.py](file:///home/zainun/git/istn/sevima-mini/app/routers/krs.py)):
     - Mengubah `examples=[None]` pada `SubmitKRSRequest.requester_nim` (UX Swagger UI bersih) dan menyelaraskan `dosen_pa_id` ke `max_length=20` sesuai kolom `krs.dosen_pa`.
     - Membuat pesan `validation_exception_handler` di `app/main.py` kontekstual (`"Data pendaftaran yang dikirimkan tidak valid"` khusus `/api/pmb*`, `"Data permintaan yang dikirimkan tidak valid"` untuk `/api/krs*`).
  4. **Penambahan 3 Tes Regresi Keras** di [tests/test_krs_workflow.py](file:///home/zainun/git/istn/sevima-mini/tests/test_krs_workflow.py):
     - `test_model_krs_melarang_mutasi_status_langsung_di_luar_transition`
     - `test_stale_data_error_asli_dua_sesi_diterjemahkan_ke_krs_lock_error` (konflik `version_id_col` dua sesi SQLAlchemy nyata → `KRSLockError` 409)
     - `test_approve_krs_rollback_atomik_saat_flush_setelah_update_krs_gagal` (error SQL saat `INSERT INTO krs_log` pasca-`UPDATE krs` via SQLAlchemy `before_cursor_execute` → rollback penuh)
  5. **Hasil Eksekusi:** Seluruh suite proyek (`pytest -q`) lulus **215/215 passed** (0 failed).
- **Keputusan Arsitektur Utama:**
  1. **Model-Level Invariant Enforcement (`@validates("status")`):** Memindahkan penegakan larangan mutasi langsung `krs.status = ...` dari sekadar konvensi/AST ke invarian runtime pada kelas `KRS`, sehingga tidak mungkin dilanggar dari modul mana pun.
  2. **ContextVar Preloaded Current-Read Courses:** Menghilangkan state mutable di instance `KRSManager` sekaligus mencegah stale MVCC read dan query duplikat di dalam `submit_krs()` tanpa mengubah kontrak publik `validate_krs(nim, semester)`.
- **Commit terkait:** `e5a7a39` - `fix(krs): harden status guard, MySQL current-read locking, rollback safety, ContextVar, and audit regression tests [AI-Assisted]`

### Refleksi (Observe - Plan - Act - Reflect)
- **Observe:** Audit 12 butir menemukan celah halus di luar happy-path: `_krs_terkunci()` di luar `try` pada `add_course`/`remove_course`, bacaan `krs_detail` non-locking pada `remove_course` di MySQL `REPEATABLE READ`, state mutable instance saat `submit_krs`, belum terkuncinya mutasi `krs.status` di level model, serta belum adanya tes `StaleDataError` dua-sesi nyata dan rollback pasca-SQL-`UPDATE`.
- **Plan:** Memperbaiki setiap celah secara presisi tanpa memecah kompatibilitas tes lama, lalu mengunci tiap perbaikan dengan tes regresi nyata (termasuk `before_cursor_execute` dan dua `Session` SQLAlchemy paralel).
- **Act:** Memperbarui 8 file (`models/krs.py`, `services/krs_manager.py`, `schemas/krs.py`, `main.py`, `routers/krs.py`, `test_krs_manager.py`, `test_api_krs.py`, `test_krs_workflow.py`), menjalankan seluruh 215 tes pytest (100% lulus), lalu melakukan commit dan pencatatan log AI.
- **Reflect:** Siklus audit kritis diikuti perbaikan bertarget + tes regresi nyata (bukan hanya mock dangkal) menutup celah konkurensi dan integritas yang sulit terlihat pada pengujian standar.









