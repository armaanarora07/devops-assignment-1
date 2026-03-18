from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import psycopg2
import os
import time

app = FastAPI()

# ---------- DB Connection ----------
def get_connection():
    return psycopg2.connect(
        host=os.environ["POSTGRES_HOST"],
        database=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        port=int(os.environ.get("POSTGRES_PORT", 5432)),
    )

# ---------- Auto-create table on startup ----------
@app.on_event("startup")
def create_table():
    retries = 5
    while retries:
        try:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS records (
                    id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL,
                    value TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
            cur.close()
            conn.close()
            print("Table ready.")
            break
        except Exception as e:
            print(f"DB not ready, retrying... ({e})")
            retries -= 1
            time.sleep(3)
    if retries == 0:
        raise RuntimeError("Database not reachable after startup retries")

# ---------- Request Model ----------
class Record(BaseModel):
    name: str
    value: str

# ---------- POST /records ----------
@app.post("/records", status_code=201)
def insert_record(record: Record):
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO records (name, value) VALUES (%s, %s) RETURNING id",
            (record.name, record.value)
        )
        new_id = cur.fetchone()[0]
        conn.commit()
        cur.close()
        conn.close()
        return {"id": new_id, "name": record.name, "value": record.value}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ---------- GET /records ----------
@app.get("/records")
def get_records():
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, name, value, created_at FROM records ORDER BY id")
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return [
            {"id": r[0], "name": r[1], "value": r[2], "created_at": str(r[3])}
            for r in rows
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ---------- GET /health ----------
@app.get("/health")
def health():
    try:
        conn = get_connection()
        conn.close()
        return {"status": "ok", "db": "connected"}
    except Exception as e:
        raise HTTPException(status_code=503, detail={"status": "degraded", "db": str(e)})
