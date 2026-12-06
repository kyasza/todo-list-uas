from datetime import date, timedelta

import pytest

import todo
from app import create_app


@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "test.db")


@pytest.fixture
def client(db_path):
    return create_app(db_path).test_client()


def page(client, url="/"):
    return client.get(url).get_data(as_text=True)


def tambah(client, **kw):
    form = {"title": "Belajar CI/CD", "priority": "Sedang"}
    form.update(kw)
    return client.post("/add", data=form)


# ---------- Halaman & navigasi ----------
def test_dashboard_terbuka_dengan_sapaan(client):
    response = client.get("/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Dashboard" in html
    assert "Mahasiswa" in html  # nama pengguna di sapaan dan header
    assert "Belum ada tugas" in html


@pytest.mark.parametrize("url", ["/", "/tasks", "/priority", "/done", "/tasks/new"])
def test_semua_halaman_terbuka_dan_punya_sidebar(client, url):
    response = client.get(url)
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    for tujuan in ['href="/"', 'href="/tasks"', 'href="/priority"',
                   'href="/done"', 'href="/tasks/new"']:
        assert tujuan in html


def test_menu_aktif_sesuai_halaman(client):
    assert 'href="/priority" class="active"' in page(client, "/priority")
    assert 'href="/done" class="active"' in page(client, "/done")
    assert 'href="/" class="active"' in page(client, "/")


def test_header_punya_pencarian_tanggal_dan_pengguna(client):
    html = page(client)
    assert 'action="/tasks"' in html
    assert 'name="q"' in html
    assert "date-chip" in html
    assert 'class="avatar"' in html


def test_alamat_tidak_dikenal_menghasilkan_404(client):
    response = client.get("/halaman-tidak-ada")
    assert response.status_code == 404
    assert "Kembali ke Dashboard" in response.get_data(as_text=True)


# ---------- Tambah ----------
def test_tambah_tugas_muncul_di_semua_tugas_dan_dashboard(client):
    response = tambah(client, description="Catatan penting", category="Kuliah",
                      deadline="2030-01-01")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/tasks")
    html = page(client, "/tasks")
    assert "Belajar CI/CD" in html
    assert "Catatan penting" in html
    assert "Kuliah" in html
    dash = page(client)
    assert 'id="stat-total">1<' in dash
    assert 'id="stat-pending">1<' in dash
    assert "Belajar CI/CD" in dash  # muncul di Tugas Terbaru


def test_judul_kosong_menampilkan_pesan_kesalahan(client):
    response = tambah(client, title="   ")
    assert response.status_code == 400
    assert "Judul tugas wajib diisi." in response.get_data(as_text=True)
    assert "Belum ada tugas" in page(client, "/tasks")


def test_tanggal_tidak_valid_ditolak(client):
    response = tambah(client, deadline="bukan-tanggal")
    assert response.status_code == 400
    assert "Format deadline tidak valid." in response.get_data(as_text=True)


def test_form_tambah_punya_tombol_simpan_dan_batal(client):
    html = page(client, "/tasks/new")
    assert "Simpan Tugas" in html
    assert "Batal" in html


# ---------- Edit ----------
def test_form_edit_terisi_data_lama(client):
    tambah(client, title="Judul Lama")
    html = page(client, "/edit/1")
    assert "Edit Tugas" in html
    assert 'value="Judul Lama"' in html


def test_edit_tugas_berhasil(client):
    tambah(client, title="Judul Lama")
    response = client.post("/edit/1", data={"title": "Judul Baru",
                                            "priority": "Tinggi"})
    assert response.status_code == 302
    html = page(client, "/tasks")
    assert "Judul Baru" in html
    assert "Judul Lama" not in html


def test_edit_dengan_data_salah_ditolak(client):
    tambah(client)
    response = client.post("/edit/1", data={"title": "", "priority": "Sedang"})
    assert response.status_code == 400
    assert "Belajar CI/CD" in page(client, "/tasks")  # data lama tidak berubah


def test_alamat_lama_edit_diarahkan_ke_halaman_edit(client):
    tambah(client)
    response = client.get("/?edit=1")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/edit/1")


# ---------- Status ----------
def test_ubah_status_tugas_dan_dashboard(client):
    tambah(client)
    client.post("/toggle/1")
    html = page(client)
    assert 'id="stat-done">1<' in html
    assert 'id="stat-pending">0<' in html
    assert 'id="stat-percent">100%<' in html
    client.post("/toggle/1")
    assert 'id="stat-pending">1<' in page(client)


def test_halaman_tugas_selesai_dan_kembalikan_status(client):
    tambah(client, title="Tugas Beres")
    assert "Tugas Beres" not in page(client, "/done")
    client.post("/toggle/1")
    html = page(client, "/done")
    assert "Tugas Beres" in html
    assert "Kembalikan ke Belum Selesai" in html
    client.post("/toggle/1")  # dikembalikan
    assert "Belum ada tugas yang selesai" in page(client, "/done")
    assert "Tugas Beres" in page(client, "/tasks")


def test_toggle_kembali_ke_halaman_asal(client):
    tambah(client)
    response = client.post("/toggle/1", headers={"Referer": "http://localhost/done"})
    assert response.headers["Location"] == "http://localhost/done"


def test_toggle_mengabaikan_referer_dari_situs_lain(client):
    tambah(client)
    response = client.post("/toggle/1", headers={"Referer": "http://situs-lain.com/x"})
    assert "situs-lain" not in response.headers["Location"]


# ---------- Hapus ----------
def test_hapus_tugas(client):
    tambah(client)
    client.post("/delete/1")
    assert "Belum ada tugas" in page(client, "/tasks")


def test_hapus_memakai_konfirmasi(client):
    tambah(client)
    assert "confirm(" in page(client, "/tasks")


def test_tugas_tidak_ditemukan_menghasilkan_404(client):
    assert client.post("/delete/999").status_code == 404
    assert client.post("/toggle/999").status_code == 404
    assert client.post("/edit/999", data={"title": "x"}).status_code == 404
    assert client.get("/edit/999").status_code == 404


# ---------- Pencarian, filter, prioritas ----------
def test_pencarian_dan_filter_di_semua_tugas(client):
    tambah(client, title="Belajar Python", priority="Tinggi")
    tambah(client, title="Beli Buku", priority="Rendah")
    client.post("/toggle/1")
    assert "Beli Buku" not in page(client, "/tasks?q=python")
    assert "Belajar Python" not in page(client, "/tasks?status=Belum Selesai")
    html = page(client, "/tasks?priority=Rendah")
    assert "Beli Buku" in html and "Belajar Python" not in html
    assert "Tidak ada tugas yang cocok" in page(client, "/tasks?q=tidakada")


def test_halaman_prioritas_mengelompokkan_tugas(client):
    tambah(client, title="Tugas Penting", priority="Tinggi", deadline="2030-05-05")
    tambah(client, title="Tugas Santai", priority="Rendah")
    html = page(client, "/priority")
    assert "Prioritas Tinggi" in html and "Prioritas Sedang" in html
    assert "Prioritas Rendah" in html
    assert "Tugas Penting" in html and "Tugas Santai" in html
    assert "05-05-2030" in html  # deadline tampil
    assert html.index("Tugas Penting") < html.index("Tugas Santai")  # Tinggi dulu


def test_dashboard_menampilkan_ringkasan_prioritas_dan_persentase(client):
    tambah(client, title="A", priority="Tinggi")
    tambah(client, title="B", priority="Tinggi")
    tambah(client, title="C", priority="Rendah")
    client.post("/toggle/3")
    html = page(client)
    assert 'id="stat-percent">33%<' in html
    assert "Ringkasan Prioritas" in html
    assert "<strong>2</strong>" in html  # 2 tugas Tinggi belum selesai


def test_penanda_terlambat_muncul(client):
    tambah(client, title="Tugas Lama", deadline="2000-01-01")
    html = page(client, "/tasks")
    assert "badge-overdue" in html
    assert 'id="stat-overdue">1<' in page(client)


# ---------- Penyimpanan & keamanan ----------
def test_data_tersimpan_permanen_di_sqlite(db_path):
    tambah(create_app(db_path).test_client(), title="Tetap Ada")
    # membuat aplikasi baru dengan database yang sama = server dijalankan ulang
    client_baru = create_app(db_path).test_client()
    assert "Tetap Ada" in page(client_baru, "/tasks")
    assert len(todo.list_tasks(db_path)) == 1


def test_teks_berbahaya_di_escape(client):
    tambah(client, title="<script>alert(1)</script>")
    assert "<script>alert(1)</script>" not in page(client, "/tasks")
    assert "<script>alert(1)</script>" not in page(client)


# ---------- Notifikasi ----------
def tgl(selisih):
    return (date.today() + timedelta(days=selisih)).isoformat()


def test_header_punya_ikon_lonceng_tanpa_badge_saat_kosong(client):
    html = page(client)
    assert 'id="notif-badge" hidden' in html
    assert "Tidak ada pengingat" in html


def test_notifikasi_muncul_otomatis_di_semua_halaman(client):
    tambah(client, title="Tugas Besok", deadline=tgl(1))
    tambah(client, title="Tugas Sekarang", deadline=tgl(0))
    tambah(client, title="Tugas Lewat", deadline=tgl(-2))
    for url in ["/", "/tasks", "/priority", "/done"]:
        html = page(client, url)
        assert "Segera Deadline" in html
        assert "Deadline Hari Ini" in html
        assert "Terlambat 2 hari" in html
        assert 'id="notif-badge" >3<' in html
    assert "Tugas Besok" in page(client)


def test_notifikasi_tidak_ganda_saat_halaman_dimuat_berulang(client):
    tambah(client, title="Tugas Besok", deadline=tgl(1))
    for _ in range(4):
        page(client)
    assert page(client).count("notif-besok") == 1
    assert 'id="notif-badge" >1<' in page(client)


def test_tandai_notifikasi_dibaca(client):
    tambah(client, deadline=tgl(1))
    page(client)
    response = client.post("/notifications/read/1")
    assert response.status_code == 302
    html = page(client)
    assert 'id="notif-badge" hidden' in html
    assert "is-read" in html


def test_tandai_semua_notifikasi_dibaca(client):
    tambah(client, title="A", deadline=tgl(0))
    tambah(client, title="B", deadline=tgl(1))
    page(client)
    client.post("/notifications/read-all")
    assert 'id="notif-badge" hidden' in page(client)


def test_tandai_notifikasi_yang_tidak_ada_menghasilkan_404(client):
    assert client.post("/notifications/read/999").status_code == 404


def test_notifikasi_hilang_saat_tugas_selesai_dihapus_atau_deadline_diubah(client):
    tambah(client, title="Tugas Besok", deadline=tgl(1))
    assert "Tugas Besok" in page(client)
    client.post("/edit/1", data={"title": "Tugas Besok", "priority": "Sedang",
                                 "deadline": tgl(0)})
    html = page(client)
    assert "Deadline Hari Ini" in html and "Segera Deadline" not in html
    client.post("/toggle/1")
    assert "Tidak ada pengingat" in page(client)
    client.post("/toggle/1")
    assert "Deadline Hari Ini" in page(client)
    client.post("/delete/1")
    assert "Tidak ada pengingat" in page(client)


def test_panel_notifikasi_bisa_disegarkan_tanpa_reload(client):
    tambah(client, title="Tugas Besok", deadline=tgl(1))
    response = client.get("/notifications/panel")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert 'data-unread="1"' in html
    assert "Tugas Besok" in html and "Tandai dibaca" in html
    assert "<html" not in html  # hanya potongan, bukan halaman penuh


def test_notifikasi_tetap_ada_setelah_aplikasi_dibuka_ulang(db_path):
    tambah(create_app(db_path).test_client(), title="Tugas Besok", deadline=tgl(1))
    client_baru = create_app(db_path).test_client()
    assert 'id="notif-badge" >1<' in page(client_baru)
