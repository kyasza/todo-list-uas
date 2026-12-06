from datetime import date, timedelta

import pytest

import todo
from todo import (ValidationError, add_todo, count_remaining, remove_todo,
                  toggle_todo)


@pytest.fixture
def db(tmp_path):
    """Database SQLite sementara untuk setiap pengujian."""
    path = str(tmp_path / "test.db")
    todo.init_db(path)
    return path


def data(**kw):
    base = {"title": "Belajar Git", "priority": "Sedang"}
    base.update(kw)
    return base


# ---------- Fungsi lama (list di memori) ----------
def test_add_todo_menambah_tugas_dengan_id_berurutan():
    todos = add_todo([], "Belajar Git")
    todos = add_todo(todos, "Kerjakan UAS")
    assert len(todos) == 2
    assert todos[1] == {"id": 2, "text": "Kerjakan UAS", "done": False}


def test_add_todo_menolak_teks_kosong():
    assert add_todo([], "") == []
    assert add_todo([], "   ") == []


def test_fungsi_lama_toggle_remove_count():
    todos = add_todo(add_todo(add_todo([], "A"), "B"), "C")
    todos = toggle_todo(todos, 2)
    assert count_remaining(todos) == 2
    assert [t["text"] for t in remove_todo(todos, 1)] == ["B", "C"]


# ---------- CRUD SQLite ----------
def test_tambah_dan_ambil_tugas(db):
    task_id = todo.create_task(db, data(description="Catatan", category="Kuliah",
                                        start_date="2026-12-01",
                                        deadline="2026-12-10", priority="Tinggi"))
    task = todo.get_task(db, task_id)
    assert task["title"] == "Belajar Git"
    assert task["category"] == "Kuliah"
    assert task["priority"] == "Tinggi"
    assert task["deadline"] == "2026-12-10"
    assert task["status"] == "Belum Selesai"


def test_id_setiap_tugas_unik_dan_tidak_dipakai_ulang(db):
    a = todo.create_task(db, data(title="A"))
    b = todo.create_task(db, data(title="B"))
    assert a != b
    todo.delete_task(db, b)
    c = todo.create_task(db, data(title="C"))
    assert c not in (a, b)


def test_kategori_kosong_memakai_default(db):
    task_id = todo.create_task(db, data(category="  "))
    assert todo.get_task(db, task_id)["category"] == "Umum"


def test_edit_tugas(db):
    task_id = todo.create_task(db, data())
    assert todo.update_task(db, task_id, data(title="Judul Baru", priority="Rendah"))
    task = todo.get_task(db, task_id)
    assert task["title"] == "Judul Baru"
    assert task["priority"] == "Rendah"


def test_edit_tugas_yang_tidak_ada_mengembalikan_false(db):
    assert todo.update_task(db, 999, data()) is False


def test_hapus_tugas(db):
    task_id = todo.create_task(db, data())
    assert todo.delete_task(db, task_id) is True
    assert todo.get_task(db, task_id) is None
    assert todo.delete_task(db, task_id) is False


# ---------- Validasi ----------
def test_judul_kosong_ditolak(db):
    with pytest.raises(ValidationError) as err:
        todo.create_task(db, data(title="   "))
    assert "title" in err.value.errors


def test_judul_terlalu_panjang_ditolak(db):
    with pytest.raises(ValidationError):
        todo.create_task(db, data(title="x" * 101))


def test_prioritas_tidak_valid_ditolak(db):
    with pytest.raises(ValidationError) as err:
        todo.create_task(db, data(priority="Super"))
    assert "priority" in err.value.errors


def test_format_tanggal_salah_ditolak(db):
    with pytest.raises(ValidationError) as err:
        todo.create_task(db, data(deadline="31/12/2026"))
    assert "deadline" in err.value.errors


def test_deadline_sebelum_tanggal_mulai_ditolak(db):
    with pytest.raises(ValidationError):
        todo.create_task(db, data(start_date="2026-12-10", deadline="2026-12-01"))


def test_tugas_tidak_valid_tidak_tersimpan(db):
    with pytest.raises(ValidationError):
        todo.create_task(db, data(title=""))
    assert todo.list_tasks(db) == []


# ---------- Status ----------
def test_ubah_status_bolak_balik(db):
    task_id = todo.create_task(db, data())
    todo.toggle_status(db, task_id)
    assert todo.get_task(db, task_id)["status"] == "Selesai"
    todo.toggle_status(db, task_id)
    assert todo.get_task(db, task_id)["status"] == "Belum Selesai"
    assert todo.toggle_status(db, 999) is False


# ---------- Pencarian dan filter ----------
def test_pencarian_berdasarkan_judul(db):
    todo.create_task(db, data(title="Belajar Python"))
    todo.create_task(db, data(title="Beli Buku"))
    hasil = todo.list_tasks(db, search="python")
    assert [t["title"] for t in hasil] == ["Belajar Python"]


def test_pencarian_karakter_persen_tidak_dianggap_wildcard(db):
    todo.create_task(db, data(title="Diskon 50%"))
    todo.create_task(db, data(title="Tugas biasa"))
    assert len(todo.list_tasks(db, search="%")) == 1


def test_filter_status_dan_prioritas(db):
    a = todo.create_task(db, data(title="A", priority="Tinggi"))
    todo.create_task(db, data(title="B", priority="Rendah"))
    todo.toggle_status(db, a)
    assert [t["title"] for t in todo.list_tasks(db, status="Selesai")] == ["A"]
    assert [t["title"] for t in todo.list_tasks(db, priority="Rendah")] == ["B"]
    assert todo.list_tasks(db, status="Selesai", priority="Rendah") == []


# ---------- Deadline / terlambat ----------
def test_tugas_terlambat_jika_deadline_lewat_dan_belum_selesai(db):
    today = date(2026, 12, 3)
    lewat = todo.create_task(db, data(title="Lewat", deadline="2026-12-01"))
    todo.create_task(db, data(title="Besok", deadline="2026-12-04"))
    todo.create_task(db, data(title="Tanpa deadline"))
    hasil = {t["title"]: t["overdue"] for t in todo.list_tasks(db, today=today)}
    assert hasil == {"Lewat": True, "Besok": False, "Tanpa deadline": False}
    todo.toggle_status(db, lewat)  # sudah selesai -> tidak terlambat lagi
    hasil = {t["title"]: t["overdue"] for t in todo.list_tasks(db, today=today)}
    assert hasil["Lewat"] is False


# ---------- Dashboard & penyimpanan permanen ----------
def test_statistik_dashboard(db):
    a = todo.create_task(db, data(title="A", deadline="2026-12-01"))
    todo.create_task(db, data(title="B"))
    c = todo.create_task(db, data(title="C"))
    todo.toggle_status(db, c)
    stats = todo.get_stats(db, today=date(2026, 12, 3))
    assert stats == {"total": 3, "done": 1, "pending": 2, "overdue": 1,
                     "percent": 33}


def test_data_tetap_ada_setelah_database_dibuka_ulang(db):
    todo.create_task(db, data(title="Permanen"))
    todo.init_db(db)  # simulasi aplikasi dijalankan ulang
    assert [t["title"] for t in todo.list_tasks(db)] == ["Permanen"]


def test_persentase_selesai_nol_saat_tidak_ada_tugas(db):
    assert todo.get_stats(db)["percent"] == 0


def test_ringkasan_prioritas_hanya_menghitung_yang_belum_selesai(db):
    a = todo.create_task(db, data(title="A", priority="Tinggi"))
    todo.create_task(db, data(title="B", priority="Tinggi"))
    todo.create_task(db, data(title="C", priority="Rendah"))
    todo.toggle_status(db, a)
    summary = todo.priority_summary(db)
    assert summary == {"Tinggi": 1, "Sedang": 0, "Rendah": 1}
    assert list(summary) == ["Tinggi", "Sedang", "Rendah"]


def test_tugas_terbaru_urut_dari_id_terbesar_dan_dibatasi(db):
    for i in range(7):
        todo.create_task(db, data(title=f"T{i}"))
    hasil = todo.recent_tasks(db, limit=5)
    assert [t["title"] for t in hasil] == ["T6", "T5", "T4", "T3", "T2"]


# ---------- Notifikasi pengingat deadline ----------
HARI_INI = date(2026, 12, 10)


def hari(selisih):
    """Tanggal 'selisih' hari dari HARI_INI, dalam format YYYY-MM-DD."""
    return (HARI_INI + timedelta(days=selisih)).isoformat()


def notif(db):
    todo.sync_notifications(db, today=HARI_INI)
    return todo.list_notifications(db, today=HARI_INI)


def test_notifikasi_deadline_besok(db):
    todo.create_task(db, data(title="Besok", deadline=hari(1)))
    hasil = notif(db)
    assert len(hasil) == 1
    assert hasil[0]["kind"] == "besok" and hasil[0]["label"] == "Segera Deadline"
    assert hasil[0]["title"] == "Besok" and hasil[0]["is_read"] is False


def test_notifikasi_deadline_hari_ini(db):
    todo.create_task(db, data(title="Sekarang", deadline=hari(0)))
    hasil = notif(db)
    assert hasil[0]["kind"] == "hari_ini"
    assert hasil[0]["label"] == "Deadline Hari Ini"


def test_notifikasi_tugas_terlambat(db):
    todo.create_task(db, data(title="Lewat", deadline=hari(-3)))
    hasil = notif(db)
    assert hasil[0]["kind"] == "terlambat"
    assert "3 hari" in hasil[0]["message"]


def test_tidak_ada_notifikasi_untuk_deadline_jauh_atau_tanpa_deadline(db):
    todo.create_task(db, data(title="Jauh", deadline=hari(2)))
    todo.create_task(db, data(title="Tanpa deadline"))
    assert notif(db) == []


def test_tidak_ada_notifikasi_untuk_tugas_selesai(db):
    task_id = todo.create_task(db, data(deadline=hari(-1)))
    todo.toggle_status(db, task_id)
    assert notif(db) == []


def test_notifikasi_hilang_saat_tugas_diselesaikan(db):
    task_id = todo.create_task(db, data(deadline=hari(1)))
    assert len(notif(db)) == 1
    todo.toggle_status(db, task_id)
    assert notif(db) == []


def test_notifikasi_hilang_saat_tugas_dihapus(db):
    task_id = todo.create_task(db, data(deadline=hari(0)))
    assert len(notif(db)) == 1
    todo.delete_task(db, task_id)
    assert notif(db) == []
    assert todo.count_unread(db) == 0


def test_notifikasi_menyesuaikan_saat_deadline_diubah(db):
    task_id = todo.create_task(db, data(deadline=hari(1)))
    assert notif(db)[0]["kind"] == "besok"
    todo.update_task(db, task_id, data(deadline=hari(0)))
    hasil = notif(db)
    assert len(hasil) == 1 and hasil[0]["kind"] == "hari_ini"
    todo.update_task(db, task_id, data(deadline=hari(5)))  # masih jauh
    assert notif(db) == []


def test_notifikasi_tidak_ganda_saat_diperiksa_berulang(db):
    todo.create_task(db, data(deadline=hari(1)))
    todo.create_task(db, data(title="Lain", deadline=hari(-2)))
    for _ in range(5):
        todo.sync_notifications(db, today=HARI_INI)
    assert len(todo.list_notifications(db, today=HARI_INI)) == 2
    assert todo.count_unread(db) == 2


def test_status_dibaca_tersimpan_dan_tidak_kembali_unread(db):
    todo.create_task(db, data(deadline=hari(1)))
    notif_id = notif(db)[0]["id"]
    assert todo.mark_read(db, notif_id) is True
    assert todo.count_unread(db) == 0
    todo.sync_notifications(db, today=HARI_INI)  # halaman dimuat ulang
    todo.init_db(db)  # simulasi aplikasi ditutup lalu dibuka lagi
    hasil = notif(db)
    assert hasil[0]["is_read"] is True and todo.count_unread(db) == 0


def test_tandai_semua_dibaca(db):
    todo.create_task(db, data(title="A", deadline=hari(0)))
    todo.create_task(db, data(title="B", deadline=hari(1)))
    notif(db)
    assert todo.count_unread(db) == 2
    assert todo.mark_all_read(db) == 2
    assert todo.count_unread(db) == 0
    assert todo.mark_read(db, 9999) is False


def test_notifikasi_berganti_jenis_saat_hari_berganti(db):
    todo.create_task(db, data(deadline=hari(1)))
    assert notif(db)[0]["kind"] == "besok"
    todo.sync_notifications(db, today=HARI_INI + timedelta(days=1))
    assert [n["kind"] for n in todo.list_notifications(db, today=HARI_INI + timedelta(days=1))] == ["hari_ini"]
    todo.sync_notifications(db, today=HARI_INI + timedelta(days=2))
    assert [n["kind"] for n in todo.list_notifications(db, today=HARI_INI + timedelta(days=2))] == ["terlambat"]


def test_urutan_notifikasi_terlambat_dulu(db):
    todo.create_task(db, data(title="Besok", deadline=hari(1)))
    todo.create_task(db, data(title="Lewat", deadline=hari(-1)))
    todo.create_task(db, data(title="Hari ini", deadline=hari(0)))
    assert [n["kind"] for n in notif(db)] == ["terlambat", "hari_ini", "besok"]
