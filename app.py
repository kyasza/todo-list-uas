import os
from datetime import date, datetime
from urllib.parse import urlparse

from flask import (Flask, abort, flash, redirect, render_template, request,
                   url_for)

import todo
from todo import ValidationError

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]


def tanggal_panjang(d):
    """date(2026, 12, 3) -> 'Kamis, 3 Desember 2026'"""
    return f"{HARI[d.weekday()]}, {d.day} {BULAN[d.month - 1]} {d.year}"


def salam(jam):
    if jam < 11:
        return "Selamat pagi"
    if jam < 15:
        return "Selamat siang"
    if jam < 18:
        return "Selamat sore"
    return "Selamat malam"


def create_app(db_path=None):
    app = Flask(__name__)
    # secret_key diperlukan untuk pesan flash; ganti lewat env saat produksi
    app.secret_key = os.environ.get("SECRET_KEY", "kunci-rahasia-untuk-belajar")
    app.config["DATABASE"] = db_path or os.path.join(BASE_DIR, "todo.db")
    app.config["USER_NAME"] = os.environ.get("APP_USER", "Mahasiswa")
    todo.init_db(app.config["DATABASE"])

    def db():
        return app.config["DATABASE"]

    @app.template_filter("tanggal")
    def tanggal(value):
        """2026-12-31 -> 31-12-2026"""
        if not value:
            return "-"
        return date.fromisoformat(value).strftime("%d-%m-%Y")

    @app.context_processor
    def data_umum():
        """Data yang dipakai header di semua halaman."""
        nama = app.config["USER_NAME"]
        # Periksa deadline otomatis setiap halaman dibuka (tanpa tombol)
        todo.sync_notifications(db())
        return {
            "notifs": todo.list_notifications(db()),
            "unread_count": todo.count_unread(db()),
            "tanggal_hari_ini": tanggal_panjang(date.today()),
            "user_name": nama,
            "user_initial": nama[:1].upper(),
            "q_header": request.args.get("q", "").strip(),
        }

    def kembali():
        """Kembali ke halaman asal (jika dari situs ini), jika tidak ke dashboard."""
        ref = request.referrer
        if ref and urlparse(ref).netloc == request.host:
            return redirect(ref)
        return redirect(url_for("index"))

    def render_form(form, errors=None, edit_id=None, status_code=200):
        html = render_template("form.html", form=form, errors=errors or {},
                               edit_id=edit_id, priorities=todo.PRIORITIES)
        return html, status_code

    def new_form():
        return {"priority": "Sedang", "start_date": date.today().isoformat()}

    # ---------------- Halaman ----------------
    @app.get("/")
    def index():
        """Dashboard."""
        edit_id = request.args.get("edit", type=int)
        if edit_id is not None:  # alamat lama: /?edit=ID
            return redirect(url_for("edit", todo_id=edit_id))
        return render_template(
            "index.html",
            stats=todo.get_stats(db()),
            summary=todo.priority_summary(db()),
            recent=todo.recent_tasks(db()),
            salam=salam(datetime.now().hour),
        )

    @app.get("/tasks")
    def tasks():
        """Semua tugas + pencarian + filter."""
        q = request.args.get("q", "").strip()
        status = request.args.get("status", "")
        priority = request.args.get("priority", "")
        return render_template(
            "tasks.html",
            tasks=todo.list_tasks(db(), q, status, priority),
            q=q, status=status, priority=priority,
            priorities=todo.PRIORITIES, statuses=todo.STATUSES,
        )

    @app.get("/priority")
    def priority():
        """Tugas dikelompokkan per prioritas."""
        groups = [(p, todo.list_tasks(db(), priority=p))
                  for p in reversed(todo.PRIORITIES)]
        return render_template("priority.html", groups=groups)

    @app.get("/done")
    def done():
        """Tugas yang sudah selesai."""
        return render_template(
            "done.html", tasks=todo.list_tasks(db(), status=todo.STATUS_DONE))

    @app.get("/tasks/new")
    def new_task():
        return render_form(new_form())

    # ---------------- Aksi ----------------
    @app.post("/add")
    def add():
        try:
            todo.create_task(db(), request.form)
        except ValidationError as err:
            return render_form(request.form, err.errors, status_code=400)
        flash("Tugas berhasil ditambahkan.", "success")
        return redirect(url_for("tasks"))

    @app.route("/edit/<int:todo_id>", methods=["GET", "POST"])
    def edit(todo_id):
        task = todo.get_task(db(), todo_id)
        if task is None:
            abort(404)
        if request.method == "GET":
            return render_form(task, edit_id=todo_id)
        try:
            todo.update_task(db(), todo_id, request.form)
        except ValidationError as err:
            return render_form(request.form, err.errors, todo_id, 400)
        flash("Tugas berhasil diperbarui.", "success")
        return redirect(url_for("tasks"))

    @app.post("/toggle/<int:todo_id>")
    def toggle(todo_id):
        if not todo.toggle_status(db(), todo_id):
            abort(404)
        return kembali()

    @app.post("/delete/<int:todo_id>")
    def delete(todo_id):
        if not todo.delete_task(db(), todo_id):
            abort(404)
        flash("Tugas berhasil dihapus.", "success")
        return kembali()

    # ---------------- Notifikasi ----------------
    @app.get("/notifications/panel")
    def notif_panel():
        """Isi panel saja; dipanggil JavaScript untuk menyegarkan otomatis."""
        return render_template("_notifikasi.html")

    @app.post("/notifications/read-all")
    def notif_read_all():
        todo.mark_all_read(db())
        return kembali()

    @app.post("/notifications/read/<int:notif_id>")
    def notif_read(notif_id):
        if not todo.mark_read(db(), notif_id):
            abort(404)
        return kembali()

    @app.errorhandler(404)
    def not_found(_):
        return render_template("404.html"), 404

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
