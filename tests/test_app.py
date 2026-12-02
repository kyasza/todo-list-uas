from app import create_app


def make_client():
    return create_app().test_client()


def page(client):
    return client.get("/").get_data(as_text=True)


def test_halaman_utama_terbuka():
    response = make_client().get("/")
    assert response.status_code == 200
    assert "Daftar Tugas" in response.get_data(as_text=True)


def test_tambah_tugas_muncul_di_halaman():
    client = make_client()
    client.post("/add", data={"text": "Belajar CI/CD"})
    html = page(client)
    assert "Belajar CI/CD" in html
    assert "1 tugas belum selesai" in html


def test_tugas_kosong_tidak_ditambahkan():
    client = make_client()
    client.post("/add", data={"text": "   "})
    assert "Belum ada tugas" in page(client)


def test_toggle_menyelesaikan_tugas():
    client = make_client()
    client.post("/add", data={"text": "Tugas A"})
    client.post("/toggle/1")
    assert "Semua tugas selesai." in page(client)


def test_hapus_tugas():
    client = make_client()
    client.post("/add", data={"text": "Tugas A"})
    client.post("/delete/1")
    assert "Belum ada tugas" in page(client)


def test_teks_berbahaya_di_escape():
    client = make_client()
    client.post("/add", data={"text": "<script>alert(1)</script>"})
    assert "<script>alert(1)</script>" not in page(client)
