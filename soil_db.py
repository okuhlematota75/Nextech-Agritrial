import sqlite3

def soil_db():
    conn = sqlite3.connect("plant_data.db")
    cursor = conn.cursor()
    cursor.execute("""
CREATE TABLE IF NOT EXISTS soil_data(
id INTEGER PRIMARY KEY AUTOINCREMENT,
site TEXT NOT NULL,
week INTEGER,
crop Text NOT NULL,
date TEXT NOT NULL,
soil_type TEXT NOT NULL,
treatment TEXT NOT NULL,
temperature NUMERIC,
humidity NUMERIC,
ph NUMERIC,
nitrate REAL
)
""")
    have = [row[1] for row in cursor.execute("PRAGMA table_info(soil_data)")]
    if "location" not in have:
        cursor.execute("ALTER TABLE soil_data ADD COLUMN location TEXT")
    conn.commit()
    conn.close()

soil_db()
    