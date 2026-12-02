from flask import Flask, redirect, render_template, request, url_for

from todo import add_todo, count_remaining, remove_todo, toggle_todo


def create_app():
    app = Flask(__name__)
    todos = []  # penyimpanan sementara di memori (hilang saat server dimatikan)

    @app.get("/")
    def index():
        return render_template(
            "index.html", todos=todos, remaining=count_remaining(todos)
        )

    @app.post("/add")
    def add():
        todos[:] = add_todo(todos, request.form.get("text", ""))
        return redirect(url_for("index"))

    @app.post("/toggle/<int:todo_id>")
    def toggle(todo_id):
        todos[:] = toggle_todo(todos, todo_id)
        return redirect(url_for("index"))

    @app.post("/delete/<int:todo_id>")
    def delete(todo_id):
        todos[:] = remove_todo(todos, todo_id)
        return redirect(url_for("index"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
