"""Logika To-Do List (tanpa Flask) supaya mudah diuji otomatis.

File ini berisi dua bagian:
1. Fungsi lama berbasis list di memori (add_todo, toggle_todo, remove_todo,
   count_remaining) - tetap dipertahankan.
2. Fungsi baru berbasis SQLite untuk menyimpan tugas secara permanen.
"""

import sqlite3
from datetime import date, datetime

# ---------------------------------------------------------------------------
# Konstanta
# ---------------------------------------------------------------------------
PRIORITIES = ["Rendah", "Sedang", "Tinggi"]
STATUS_PENDING = "Belum Selesai"
STATUS_DONE = "Selesai"
STATUSES = [STATUS_PENDING, STATUS_DONE]

MAX_TITLE = 100
MAX_DESCRIPTION = 500
MAX_CATEGORY = 30
DEFAULT_CATEGORY = "Umum"


class ValidationError(ValueError):
    """Dilempar saat input tugas tidak valid. Isinya: dict {nama_field: pesan}."""

    def __init__(self, errors):
        super().__init__("; ".join(errors.values()))
        self.errors = errors


# ---------------------------------------------------------------------------
# BAGIAN 1: Fungsi lama (list di memori) - dipertahankan
# ---------------------------------------------------------------------------
def add_todo(todos, text):
    clean = str(text or "").strip()
    if not clean:
        return todos
    next_id = max((t["id"] for t in todos), default=0) + 1
    return todos + [{"id": next_id, "text": clean, "done": False}]


def toggle_todo(todos, todo_id):
    return [
        {**t, "done": not t["done"]} if t["id"] == todo_id else t
        for t in todos
    ]


def remove_todo(todos, todo_id):
    return [t for t in todos if t["id"] != todo_id]


def count_remaining(todos):
    return sum(1 for t in todos if not t["done"])


# ---------------------------------------------------------------------------
# BAGIAN 2: Database SQLite
# ---------------------------------------------------------------------------
def get_connection(db_path):
    """Membuka koneksi SQLite. Hasil query bisa diakses seperti dict."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path):
    """Membuat tabel tasks jika belum ada. Aman dipanggil berkali-kali."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                category    TEXT NOT NULL DEFAULT 'Umum',
                start_date  TEXT,
                deadline    TEXT,
                priority    TEXT NOT NULL DEFAULT 'Sedang',
                status      TEXT NOT NULL DEFAULT 'Belum Selesai'
            )
            """
        )
        # Notifikasi pengingat. UNIQUE mencegah notifikasi ganda.
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS notifications (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id   INTEGER NOT NULL,
                kind      TEXT NOT NULL,
                deadline  TEXT NOT NULL,
                is_read   INTEGER NOT NULL DEFAULT 0,
                UNIQUE (task_id, kind, deadline)
            )
            """
        )
    # `with` pada sqlite3 hanya commit, tidak menutup koneksi
    conn.close()


# ---------------------------------------------------------------------------
# Validasi
# ---------------------------------------------------------------------------
def parse_date(value):
    """Mengubah teks 'YYYY-MM-DD' menjadi date. Mengembalikan None jika kosong.
    Melempar ValueError jika formatnya salah."""
    value = str(value or "").strip()
    if not value:
        return None
    return datetime.strptime(value, "%Y-%m-%d").date()


def validate_task(data):
    """Memeriksa dan membersihkan input tugas.

    Mengembalikan dict bersih, atau melempar ValidationError.
    """
    errors = {}
    title = str(data.get("title") or "").strip()
    description = str(data.get("description") or "").strip()
    category = str(data.get("category") or "").strip() or DEFAULT_CATEGORY
    priority = str(data.get("priority") or "Sedang").strip()

    if not title:
        errors["title"] = "Judul tugas wajib diisi."
    elif len(title) > MAX_TITLE:
        errors["title"] = f"Judul maksimal {MAX_TITLE} karakter."

    if len(description) > MAX_DESCRIPTION:
        errors["description"] = f"Deskripsi maksimal {MAX_DESCRIPTION} karakter."

    if len(category) > MAX_CATEGORY:
        errors["category"] = f"Kategori maksimal {MAX_CATEGORY} karakter."

    if priority not in PRIORITIES:
        errors["priority"] = "Prioritas harus Rendah, Sedang, atau Tinggi."

    start = deadline = None
    try:
        start = parse_date(data.get("start_date"))
    except ValueError:
        errors["start_date"] = "Format tanggal pengerjaan tidak valid."
    try:
        deadline = parse_date(data.get("deadline"))
    except ValueError:
        errors["deadline"] = "Format deadline tidak valid."

    if start and deadline and deadline < start:
        errors["deadline"] = "Deadline tidak boleh sebelum tanggal pengerjaan."

    if errors:
        raise ValidationError(errors)

    return {
        "title": title,
        "description": description,
        "category": category,
        "start_date": start.isoformat() if start else None,
        "deadline": deadline.isoformat() if deadline else None,
        "priority": priority,
    }


# ---------------------------------------------------------------------------
# CRUD
# ---------------------------------------------------------------------------
def is_overdue(task, today=None):
    """Tugas terlambat = belum selesai dan deadline sudah lewat."""
    today = today or date.today()
    if task["status"] == STATUS_DONE or not task["deadline"]:
        return False
    return date.fromisoformat(task["deadline"]) < today


def _to_dict(row, today=None):
    task = dict(row)
    task["overdue"] = is_overdue(task, today)
    return task


def create_task(db_path, data):
    """Menambah tugas baru. Mengembalikan ID tugas (unik, otomatis)."""
    clean = validate_task(data)
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """INSERT INTO tasks (title, description, category, start_date,
                                  deadline, priority, status)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (clean["title"], clean["description"], clean["category"],
             clean["start_date"], clean["deadline"], clean["priority"],
             STATUS_PENDING),
        )
        new_id = cur.lastrowid
    conn.close()
    return new_id


def get_task(db_path, task_id):
    """Mengambil satu tugas, atau None jika tidak ada."""
    conn = get_connection(db_path)
    row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    conn.close()
    return _to_dict(row) if row else None


def update_task(db_path, task_id, data):
    """Mengubah isi tugas. Mengembalikan True jika tugas ditemukan."""
    clean = validate_task(data)
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """UPDATE tasks SET title = ?, description = ?, category = ?,
                                start_date = ?, deadline = ?, priority = ?
               WHERE id = ?""",
            (clean["title"], clean["description"], clean["category"],
             clean["start_date"], clean["deadline"], clean["priority"],
             task_id),
        )
        found = cur.rowcount > 0
    conn.close()
    return found


def toggle_status(db_path, task_id):
    """Membalik status Belum Selesai <-> Selesai. True jika tugas ditemukan."""
    task = get_task(db_path, task_id)
    if task is None:
        return False
    new_status = STATUS_PENDING if task["status"] == STATUS_DONE else STATUS_DONE
    with get_connection(db_path) as conn:
        conn.execute("UPDATE tasks SET status = ? WHERE id = ?",
                     (new_status, task_id))
    conn.close()
    return True


def delete_task(db_path, task_id):
    """Menghapus tugas. True jika ada yang terhapus."""
    with get_connection(db_path) as conn:
        cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        deleted = cur.rowcount > 0
        conn.execute("DELETE FROM notifications WHERE task_id = ?", (task_id,))
    conn.close()
    return deleted


def list_tasks(db_path, search="", status="", priority="", today=None):
    """Daftar tugas, bisa dicari berdasarkan judul dan difilter.

    Urutan: belum selesai dulu, lalu deadline terdekat, lalu ID terbaru.
    """
    sql = "SELECT * FROM tasks WHERE 1=1"
    params = []

    search = str(search or "").strip()
    if search:
        escaped = (search.replace("\\", "\\\\")
                         .replace("%", "\\%").replace("_", "\\_"))
        sql += " AND title LIKE ? ESCAPE '\\'"
        params.append(f"%{escaped}%")
    if status in STATUSES:
        sql += " AND status = ?"
        params.append(status)
    if priority in PRIORITIES:
        sql += " AND priority = ?"
        params.append(priority)

    sql += (" ORDER BY (status = 'Selesai'), (deadline IS NULL), deadline,"
            " id DESC")

    conn = get_connection(db_path)
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [_to_dict(r, today) for r in rows]


def get_stats(db_path, today=None):
    """Angka untuk dashboard: total, selesai, belum selesai, terlambat."""
    tasks = list_tasks(db_path, today=today)
    done = sum(1 for t in tasks if t["status"] == STATUS_DONE)
    total = len(tasks)
    return {
        "total": total,
        "done": done,
        "pending": total - done,
        "overdue": sum(1 for t in tasks if t["overdue"]),
        "percent": round(done * 100 / total) if total else 0,
    }


def priority_summary(db_path):
    """Jumlah tugas BELUM selesai per prioritas, urut Tinggi -> Rendah."""
    summary = {p: 0 for p in reversed(PRIORITIES)}
    for t in list_tasks(db_path, status=STATUS_PENDING):
        summary[t["priority"]] += 1
    return summary


def recent_tasks(db_path, limit=5):
    """Tugas yang paling baru ditambahkan (ID terbesar lebih dulu)."""
    return sorted(list_tasks(db_path), key=lambda t: t["id"], reverse=True)[:limit]


# ---------------------------------------------------------------------------
# BAGIAN 3: Notifikasi pengingat deadline
# ---------------------------------------------------------------------------
KIND_BESOK = "besok"
KIND_HARI_INI = "hari_ini"
KIND_TERLAMBAT = "terlambat"

# Urutan tampil: yang paling mendesak di atas
KIND_LABELS = {
    KIND_TERLAMBAT: "Terlambat",
    KIND_HARI_INI: "Deadline Hari Ini",
    KIND_BESOK: "Segera Deadline",
}


def notification_kind(task, today=None):
    """Jenis pengingat sebuah tugas hari ini, atau None jika tidak perlu.

    - Tugas selesai atau tanpa deadline: tidak ada pengingat.
    - Deadline sudah lewat: terlambat. Deadline hari ini: hari_ini.
      Deadline besok: besok. Selebihnya: tidak ada.
    """
    today = today or date.today()
    if task["status"] == STATUS_DONE or not task["deadline"]:
        return None
    selisih = (date.fromisoformat(task["deadline"]) - today).days
    if selisih < 0:
        return KIND_TERLAMBAT
    if selisih == 0:
        return KIND_HARI_INI
    if selisih == 1:
        return KIND_BESOK
    return None


def sync_notifications(db_path, today=None):
    """Menyamakan tabel notifications dengan kondisi tugas saat ini.

    Dipanggil setiap halaman dibuka. Aman dipanggil berkali-kali:
    - pengingat baru dibuat hanya jika belum ada (tidak ganda),
    - pengingat yang tidak berlaku lagi dihapus (tugas selesai, dihapus,
      deadline diubah, atau jenisnya berganti).
    """
    today = today or date.today()
    valid = set()
    for t in list_tasks(db_path, today=today):
        kind = notification_kind(t, today)
        if kind:
            valid.add((t["id"], kind, t["deadline"]))

    conn = get_connection(db_path)
    with conn:
        rows = conn.execute(
            "SELECT id, task_id, kind, deadline FROM notifications").fetchall()
        existing = {(r["task_id"], r["kind"], r["deadline"]): r["id"] for r in rows}
        for key in valid - existing.keys():
            conn.execute(
                "INSERT OR IGNORE INTO notifications (task_id, kind, deadline)"
                " VALUES (?, ?, ?)", key)
        for key, notif_id in existing.items():
            if key not in valid:
                conn.execute("DELETE FROM notifications WHERE id = ?", (notif_id,))
    conn.close()


def _pesan(kind, deadline, today):
    if kind == KIND_BESOK:
        return "Deadline besok. Segera selesaikan tugas ini."
    if kind == KIND_HARI_INI:
        return "Deadline hari ini. Jangan sampai terlewat."
    hari = (today - date.fromisoformat(deadline)).days
    return f"Terlambat {hari} hari dan belum selesai."


def list_notifications(db_path, today=None):
    """Daftar notifikasi: belum dibaca dulu, lalu yang paling mendesak."""
    today = today or date.today()
    conn = get_connection(db_path)
    rows = conn.execute(
        """SELECT n.id, n.task_id, n.kind, n.deadline, n.is_read, t.title
           FROM notifications n JOIN tasks t ON t.id = n.task_id"""
    ).fetchall()
    conn.close()
    order = list(KIND_LABELS)
    items = [{
        "id": r["id"], "task_id": r["task_id"], "title": r["title"],
        "kind": r["kind"], "label": KIND_LABELS[r["kind"]],
        "deadline": r["deadline"], "is_read": bool(r["is_read"]),
        "message": _pesan(r["kind"], r["deadline"], today),
    } for r in rows]
    items.sort(key=lambda n: (n["is_read"], order.index(n["kind"]), -n["id"]))
    return items


def count_unread(db_path):
    conn = get_connection(db_path)
    total = conn.execute(
        "SELECT COUNT(*) FROM notifications WHERE is_read = 0").fetchone()[0]
    conn.close()
    return total


def mark_read(db_path, notif_id):
    """Menandai satu notifikasi sudah dibaca. True jika notifikasi ada."""
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "UPDATE notifications SET is_read = 1 WHERE id = ?", (notif_id,))
        found = cur.rowcount > 0
    conn.close()
    return found


def mark_all_read(db_path):
    """Menandai semua notifikasi sudah dibaca. Mengembalikan jumlahnya."""
    with get_connection(db_path) as conn:
        cur = conn.execute("UPDATE notifications SET is_read = 1 WHERE is_read = 0")
        changed = cur.rowcount
    conn.close()
    return changed
