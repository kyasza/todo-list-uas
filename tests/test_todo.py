from todo import add_todo, count_remaining, remove_todo, toggle_todo


def test_add_todo_menambah_tugas_dengan_id_berurutan():
    todos = add_todo([], "Belajar Git")
    todos = add_todo(todos, "Kerjakan UAS")
    assert len(todos) == 2
    assert todos[1] == {"id": 2, "text": "Kerjakan UAS", "done": False}


def test_add_todo_menolak_teks_kosong():
    assert add_todo([], "") == []
    assert add_todo([], "   ") == []


def test_add_todo_memangkas_spasi():
    assert add_todo([], "  Cuci baju  ")[0]["text"] == "Cuci baju"


def test_toggle_todo_membalik_status():
    todos = add_todo([], "Tugas A")
    todos = toggle_todo(todos, 1)
    assert todos[0]["done"] is True
    todos = toggle_todo(todos, 1)
    assert todos[0]["done"] is False


def test_remove_todo_menghapus_sesuai_id():
    todos = add_todo(add_todo([], "A"), "B")
    todos = remove_todo(todos, 1)
    assert [t["text"] for t in todos] == ["B"]


def test_count_remaining_menghitung_yang_belum_selesai():
    todos = add_todo(add_todo(add_todo([], "A"), "B"), "C")
    todos = toggle_todo(todos, 2)
    assert count_remaining(todos) == 2
