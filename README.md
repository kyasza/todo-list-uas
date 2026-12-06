KELOMPOK 4
NAYLA ARTHA MEVIA SUMIA     F5212510009
ZASKYA PUTRI SAFANDRA       F5212510023
MEUTHIA SARI RUSDY          F5212510027
NAILAH AFIFAH               F5212520034
STEVALIA BINDI RAHMANIA     F5212520040

# TugasKu - Manajemen Tugas Pribadi (Project UAS)

Aplikasi web manajemen tugas pribadi berbasis Python + Flask dengan penyimpanan SQLite.
Dikembangkan dari project To-Do List sederhana untuk UAS: DevOps, CI/CD dengan GitHub Actions, dan pengujian otomatis.

## Halaman
| Alamat | Halaman | Isi |
|---|---|---|
| `/` | Dashboard | Sapaan, statistik, persentase selesai, ringkasan prioritas, tugas terbaru |
| `/tasks` | Semua Tugas | Daftar tugas, pencarian judul, filter status dan prioritas |
| `/priority` | Tugas Prioritas | Tugas dikelompokkan Tinggi, Sedang, Rendah |
| `/done` | Tugas Selesai | Tugas selesai, bisa dikembalikan ke Belum Selesai |
| `/tasks/new` dan `/edit/<id>` | Tambah/Edit Tugas | Formulir dengan validasi |

Tema warna: pastel lavender (Lavender, Petal Frost, Glaucous, Persian Blue, Midnight Violet).
Nama pengguna di header bisa diganti lewat variabel lingkungan `APP_USER`.

## Fitur
- Dashboard: total tugas, selesai, belum selesai, dan terlambat
- CRUD tugas: tambah, lihat, edit, hapus (dengan konfirmasi sebelum hapus)
- Judul, deskripsi, kategori, tanggal pengerjaan, dan deadline
- Prioritas: Rendah, Sedang, Tinggi
- Status: Belum Selesai dan Selesai
- Pencarian berdasarkan judul
- Filter berdasarkan status dan prioritas
- Penanda "Terlambat" untuk tugas belum selesai yang melewati deadline
- Notifikasi pengingat deadline (ikon lonceng di header): Segera Deadline (1 hari lagi), Deadline Hari Ini, dan Terlambat. Ada jumlah belum dibaca dan tombol "Tandai dibaca"
- Data tersimpan permanen di SQLite (file `todo.db`, dibuat otomatis)
- Validasi input (judul wajib, panjang teks, format tanggal, deadline tidak boleh sebelum tanggal pengerjaan)

## Struktur folder
```
app.py                  aplikasi Flask (route / alamat halaman)
todo.py                 logika tugas + database SQLite + validasi (diuji otomatis)
templates/base.html     kerangka halaman: sidebar kiri + header atas
templates/_task.html    komponen kartu/baris tugas yang dipakai ulang
templates/index.html    halaman Dashboard
templates/tasks.html    halaman Semua Tugas
templates/priority.html halaman Tugas Prioritas
templates/done.html     halaman Tugas Selesai
templates/form.html     halaman Tambah/Edit Tugas
templates/_notifikasi.html isi panel notifikasi (lonceng di header)
templates/404.html      halaman tidak ditemukan
static/style.css        CSS tema lavender (responsif)
tests/test_todo.py      pengujian logika dan database
tests/test_app.py       pengujian halaman web dan navigasi
requirements.txt        daftar dependensi
pytest.ini              konfigurasi pytest
.github/workflows/      pipeline CI/CD (ci_pipeline.yml)
todo.db                 database SQLite (dibuat otomatis, tidak masuk Git)
```

## Cara kerja notifikasi
- Setiap halaman dibuka, aplikasi memeriksa deadline berdasarkan tanggal hari ini (`sync_notifications` di `todo.py`).
- Pengingat dibuat untuk tugas **belum selesai** yang deadline-nya besok, hari ini, atau sudah lewat. Tugas selesai tidak diingatkan.
- Pengingat disimpan di tabel `notifications` (SQLite) dengan aturan unik per tugas, jenis, dan deadline, sehingga tidak ganda dan status "sudah dibaca" tetap ada setelah aplikasi ditutup.
- Jika tugas dihapus, diselesaikan, atau deadline-nya diubah, pengingat lama otomatis dihapus atau disesuaikan.
- Panel disegarkan otomatis tiap 60 detik. Klik "Aktifkan notifikasi browser" di panel untuk notifikasi pop-up (perlu izin browser).

## Instalasi dan menjalankan
```bash
python -m venv env
.\env\Scripts\activate        # Windows (Mac/Linux: source env/bin/activate)
pip install -r requirements.txt
python app.py
```
Buka http://127.0.0.1:5000

## Pengujian
```bash
pytest -v
```
Pengujian memakai database sementara, sehingga tidak mengubah `todo.db`.

## CI/CD
Workflow `.github/workflows/ci_pipeline.yml` berjalan otomatis pada setiap push dan pull request ke `main`:
1. **build-and-test**: install dependensi dari `requirements.txt`, jalankan `pytest`, lalu build check (kompilasi sintaks dan memastikan aplikasi bisa dibuka).
2. **deploy** (hanya saat push ke `main` dan job pertama lolos): aplikasi dikemas menjadi `todo-list-app.zip`, diekstrak dan diuji ulang (smoke test), lalu diunggah sebagai artifact GitHub Actions bernama `todo-list-app`.

Deployment di sini berupa paket yang bisa diunduh dari tab Actions, bukan hosting online.
