from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import sqlite3


app = FastAPI()


def open_todos_connection():
    todos_connection = sqlite3.connect('todos.db')
    todos_connection.row_factory = sqlite3.Row
    return todos_connection
setup_connection = open_todos_connection()
setup_connection.execute("CREATE TABLE IF NOT EXISTS todos (id INTEGER PRIMARY KEY, title TEXT, done BOOLEAN DEFAULT 0)")
setup_connection.commit()
setup_connection.close()
class NewTodoRequest(BaseModel):
    title: str
    done: bool = False
class TodoUpdateRequest(BaseModel):
    title: str | None = None
    done: bool | None = None
@app.get("/todo")
def list_all_todos():
    todos_connection = open_todos_connection()
    todo_rows = todos_connection.execute("SELECT * FROM todos").fetchall()
    todos_connection.close()
    return [dict(row) for row in todo_rows]
@app.get("/todo/{todo_id}")
def get_single_todo(todo_id: int):
    todos_connection = open_todos_connection()
    todo_row = todos_connection.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    todos_connection.close()
    if not todo_row:
        raise HTTPException(404, "Todo not found")
    return dict(todo_row)
@app.post("/todo")
def create_new_todo(new_todo: NewTodoRequest):
    todos_connection = open_todos_connection()
    insert_cursor = todos_connection.execute(
        "INSERT INTO todos (title, done) VALUES (?, ?)",
        (new_todo.title, new_todo.done)
    )
    todos_connection.commit()
    created_todo_id = insert_cursor.lastrowid
    todos_connection.close()
    return {"id": created_todo_id, "title": new_todo.title, "done": new_todo.done}
@app.put("/todo/{todo_id}")
def update_existing_todo(todo_id: int, todo_updates: TodoUpdateRequest):
    todos_connection = open_todos_connection()
    existing_todo = todos_connection.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    if not existing_todo:
        todos_connection.close()
        raise HTTPException(404, "Todo not found")

    updated_title = todo_updates.title if todo_updates.title is not None else existing_todo["title"]
    updated_done = todo_updates.done if todo_updates.done is not None else existing_todo["done"]

    todos_connection.execute(
        "UPDATE todos SET title = ?, done = ? WHERE id = ?",
        (updated_title, updated_done, todo_id)
    )
    todos_connection.commit()
    todos_connection.close()
    return {"id": todo_id, "title": updated_title, "done": updated_done}
@app.delete("/todo/{todo_id}")
def delete_existing_todo(todo_id: int):
    todos_connection = open_todos_connection()
    existing_todo = todos_connection.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    if not existing_todo:
        todos_connection.close()
        raise HTTPException(404, "Todo not found")

    todos_connection.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    todos_connection.commit()
    todos_connection.close()
    return {"ok": True}
