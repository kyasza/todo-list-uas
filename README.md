KELOMPOK 4
NAYLA ARTHA MEVIA SUMIA     F5212510009
ZASKYA PUTRI SAFANDRA       F5212510023
MEUTHIA SARI RUSDY          F5212510027
NAILAH AFIFAH               F5212520034
STEVALIA BINDI RAHMANIA     F5212520040
# To-Do List (Project UAS)

Aplikasi web To-Do List sederhana (Python + Flask) untuk Project UAS: DevOps, CI/CD dengan GitHub Actions, dan pengujian otomatis.

## Fitur
- Menambah tugas
- Menandai tugas selesai (dicoret)
- Menghapus tugas
- Menampilkan jumlah tugas yang belum selesai

Data disimpan di memori, jadi hilang saat server dimatikan.

## Struktur
```
app.py               aplikasi Flask (route)
todo.py              logika to-do (diuji otomatis)
templates/           tampilan HTML
static/              CSS
tests/               pengujian pytest
requirements.txt     daftar dependensi
.github/workflows/   pipeline CI/CD
```

## Menjalankan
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

## CI/CD
Workflow `.github/workflows/ci_pipeline.yml`:
1. **build-and-test**: install dependensi lalu jalankan `pytest` pada setiap push dan pull request ke `main`.
2. **deploy**: jika tes lolos dan kode masuk ke `main`, aplikasi dikemas menjadi `todo-list-app.zip` dan diunggah sebagai artifact.
