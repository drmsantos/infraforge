import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DB_FILE = BASE_DIR / "infraforge.db"
SCHEMA_FILE = BASE_DIR / "db" / "schema.sql"


def init_db():
    if not SCHEMA_FILE.exists():
        raise FileNotFoundError("schema.sql não encontrado")

    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON;")

    schema = SCHEMA_FILE.read_text()
    conn.executescript(schema)

    conn.commit()
    conn.close()

    print(f"✔ Banco inicializado com sucesso: {DB_FILE}")


if __name__ == "__main__":
    init_db()
