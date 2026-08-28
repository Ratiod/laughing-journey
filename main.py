from contextlib import asynccontextmanager
from pathlib import Path
import sqlite3

from fastapi import FastAPI, HTTPException, Depends, Response
from pydantic import BaseModel, Field

DB_PATH = Path(__file__).parent / "todos.db"

def open_todos_connection():
    todos_connection = sqlite3.connect(DB_PATH)
    todos_connection.row_factory = sqlite3.Row
    return todos_connection

def create_todos_table_if_missing():
    setup_connection = open_todos_connection()
    setup_connection.execute(
        "CREATE TABLE IF NOT EXISTS todos (id INTEGER PRIMARY KEY, title TEXT NOT NULL, done BOOLEAN DEFAULT 0)"
    )
    setup_connection.commit()
    setup_connection.close()

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_todos_table_if_missing()
    yield

app = FastAPI(lifespan=lifespan)

def get_todos_db():
    todos_connection = open_todos_connection()
    try:
        yield todos_connection
    finally:
        todos_connection.close()

class NewTodoRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    done: bool = False

class TodoUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    done: bool | None = None

class Todo(BaseModel):
    id: int
    title: str
    done: bool

@app.get("/todo", response_model=list[Todo])
def list_all_todos(todos_connection: sqlite3.Connection = Depends(get_todos_db)):
    todo_rows = todos_connection.execute("SELECT * FROM todos").fetchall()
    return [dict(row) for row in todo_rows]

@app.get("/todo/{todo_id}", response_model=Todo)
def get_single_todo(todo_id: int, todos_connection: sqlite3.Connection = Depends(get_todos_db)):
    todo_row = todos_connection.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    if not todo_row:
        raise HTTPException(404, "Todo not found")
    return dict(todo_row)

@app.post("/todo", response_model=Todo, status_code=201)
def create_new_todo(new_todo: NewTodoRequest, todos_connection: sqlite3.Connection = Depends(get_todos_db)):
    insert_cursor = todos_connection.execute(
        "INSERT INTO todos (title, done) VALUES (?, ?)",
        (new_todo.title, new_todo.done)
    )
    todos_connection.commit()
    created_todo_id = insert_cursor.lastrowid
    return {"id": created_todo_id, "title": new_todo.title, "done": new_todo.done}

@app.patch("/todo/{todo_id}", response_model=Todo)
def update_existing_todo(todo_id: int, todo_updates: TodoUpdateRequest, todos_connection: sqlite3.Connection = Depends(get_todos_db)):
    update_cursor = todos_connection.execute(
        "UPDATE todos SET title = COALESCE(?, title), done = COALESCE(?, done) WHERE id = ?",
        (todo_updates.title, todo_updates.done, todo_id)
    )
    if update_cursor.rowcount == 0:
        raise HTTPException(404, "Todo not found")
    todos_connection.commit()

    updated_row = todos_connection.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    return dict(updated_row)

@app.delete("/todo/{todo_id}", status_code=204)
def delete_existing_todo(todo_id: int, todos_connection: sqlite3.Connection = Depends(get_todos_db)):
    delete_cursor = todos_connection.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    if delete_cursor.rowcount == 0:
        raise HTTPException(404, "Todo not found")
    todos_connection.commit()
    return Response(status_code=204)
