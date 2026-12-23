import sqlite3

def plant_db():

 conn = sqlite3.connect("plant_data.db")
 cursor = conn.cursor()

 cursor.execute("""
 CREATE TABLE IF NOT EXISTS plant_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site TEXT NOT NULL,
    crop TEXT NOT NULL,
    date TEXT NOT NULL,
    variety TEXT,
    treatment TEXT,
    observer TEXT,
    week INTEGER,
    plot INTEGER NOT NULL,
    height NUMERIC,
    leaf_count INTEGER,
    fresh_weight NUMERIC,
    dry_weight NUMERIC,
    root_length NUMERIC,
    yield_kg NUMERIC,
    disease_pct NUMERIC,
    notes TEXT,
    soil_id INTEGER,
    is_sample INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (soil_id) REFERENCES soil_data(id)
 )
""")
 have = [row[1] for row in cursor.execute("PRAGMA table_info(plant_data)")]
 if "soil_id" not in have:
    cursor.execute("ALTER TABLE plant_data ADD COLUMN soil_id INTEGER REFERENCES soil_data(id)")
 if "is_sample" not in have:
    cursor.execute("ALTER TABLE plant_data ADD COLUMN is_sample INTEGER NOT NULL DEFAULT 0")
 conn.commit()
 conn.close()

plant_db()