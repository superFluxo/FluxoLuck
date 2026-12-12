from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sqlite3
import os

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_FILE = "casino.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id TEXT PRIMARY KEY, balance INTEGER)''')
    conn.commit()
    conn.close()

init_db()

class UserData(BaseModel):
    user_id: str
    amount: int

# Получить баланс
@app.get("/balance/{user_id}")
def get_balance(user_id: str):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT balance FROM users WHERE id = ?", (user_id,))
    res = c.fetchone()
    if res is None:
        c.execute("INSERT INTO users (id, balance) VALUES (?, ?)", (user_id, 0))
        conn.commit()
        balance = 0
    else:
        balance = res[0]
    conn.close()
    return {"balance": balance}

# Изменить баланс
@app.post("/update_balance")
def update_balance(data: UserData):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT balance FROM users WHERE id = ?", (data.user_id,))
    res = c.fetchone()
    
    if res is None:
        new_bal = data.amount
        if new_bal < 0: new_bal = 0
        c.execute("INSERT INTO users (id, balance) VALUES (?, ?)", (data.user_id, new_bal))
    else:
        new_bal = res[0] + data.amount
        if new_bal < 0: new_bal = 0
        c.execute("UPDATE users SET balance = ? WHERE id = ?", (new_bal, data.user_id))
        
    conn.commit()
    conn.close()
    return {"status": "ok", "new_balance": new_bal}

# --- АДМИНСКИЙ ЭНДПОИНТ ---
class AdminAction(BaseModel):
    password: str
    target_id: str
    amount: int

@app.post("/admin/set_balance")
def admin_set_balance(data: AdminAction):
    if data.password != "password777_66":
        raise HTTPException(status_code=403, detail="Неверный пароль")
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT balance FROM users WHERE id = ?", (data.target_id,))
    res = c.fetchone()
    
    if res is None:
        c.execute("INSERT INTO users (id, balance) VALUES (?, ?)", (data.target_id, data.amount))
    else:
        c.execute("UPDATE users SET balance = ? WHERE id = ?", (data.amount, data.target_id))
        
    conn.commit()
    conn.close()
    return {"status": "ok", "new_balance": data.amount}

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=port)
