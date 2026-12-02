"""Logika To-Do List (tanpa Flask) supaya mudah diuji otomatis."""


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
