# Adds the demo dashboard's sample data to plant_data.db.
# Run from the project folder (demo_dashboard.html must be in it):  python seed_sample_data.py
# To remove the sample rows again:                                    python seed_sample_data.py remove
import sqlite3, json, re, sys
from datetime import date, timedelta

conn = sqlite3.connect("plant_data.db")
cur = conn.cursor()

if len(sys.argv) > 1 and sys.argv[1] == "remove":
    cur.execute("DELETE FROM soil_data WHERE id IN (SELECT soil_id FROM plant_data WHERE is_sample = 1)")
    cur.execute("DELETE FROM plant_data WHERE is_sample = 1")
    conn.commit()
    print("Sample data removed.")
    sys.exit()

if cur.execute("SELECT COUNT(*) FROM plant_data WHERE is_sample = 1").fetchone()[0] > 0:
    print("Sample data is already in the database.")
    sys.exit()

# the numbers come from the demo dashboard page itself
page = open("demo_dashboard.html", encoding="utf-8").read()
text = re.search(r"var sites = (\{.*?\n    \});", page, re.S).group(1)
sites = json.loads(re.sub(r"(?<=[{,\s])(\w+)\s*:", r'"\1":', text))

COLUMNS = {"Height (cm)": "height", "Leaf count": "leaf_count", "Fresh weight (g)": "fresh_weight",
           "Root length (cm)": "root_length", "Yield (kg/plot)": "yield_kg"}
DECIMALS = {"height": 1, "leaf_count": 0, "fresh_weight": 1, "root_length": 1, "yield_kg": 2}
SOILS = ["Loam", "Sandy", "Clay"]                    # made up, the demo has no soil types
Z = [-1.6, -1.1, -0.7, -0.4, -0.1, 0.1, 0.4, 0.7, 1.1, 1.6]   # spread of the 10 plots, averages to zero
SPREAD = (sum(z * z for z in Z) / (len(Z) - 1)) ** 0.5
START = date(2026, 9, 1)

plants = 0
for s, (site, info) in enumerate(sites.items()):
    weeks = [int(w.split()[1]) for w in info["weeks"]]
    note = re.match(r"Farmer note \(Week (\d+)\): (.*)", info["note"])
    for g, group in enumerate(info["groupNames"]):
        for w, week in enumerate(weeks):
            day = (START + timedelta(days=(week - 1) * 7)).isoformat()
            # soil readings are made up too, the demo has none
            cur.execute("INSERT INTO soil_data(site, week, crop, date, soil_type, treatment, temperature, humidity, ph, nitrate) VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (site, week, info["crop"], day, SOILS[s], group, round(17 + 0.6 * week + 0.8 * s, 1),
                         60 + 3 * s + g, round(6.2 + 0.1 * s + 0.05 * g, 2), round(25 + 2 * week + 3 * g, 1)))
            soil_id = cur.lastrowid
            for plot in range(1, 11):
                row = {}
                for label, table in info["metrics"].items():
                    column = COLUMNS[label]
                    mean = table[g][w]
                    cv = info["ci"][label][0]["sd"] / info["ci"][label][0]["mean"]
                    row[column] = round(mean + Z[plot - 1] / SPREAD * cv * mean, DECIMALS[column])
                    if DECIMALS[column] == 0:
                        row[column] = int(row[column])
                notes = note.group(2) if (plot == 1 and g == 0 and week == int(note.group(1))) else None
                cur.execute("INSERT INTO plant_data(site, crop, date, variety, treatment, observer, week, plot, height, leaf_count, fresh_weight, root_length, yield_kg, notes, soil_id, is_sample) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1)",
                            (site, info["crop"], day, "Sample", group, "Sample", week, plot, row["height"], row["leaf_count"],
                             row["fresh_weight"], row["root_length"], row["yield_kg"], notes, soil_id))
                plants += 1
conn.commit()
conn.close()
print("Added", plants, "sample plant rows.")
