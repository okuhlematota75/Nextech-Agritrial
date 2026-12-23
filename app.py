from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import threading
import time
import math

app = Flask(__name__)
CORS(app)

def get_db():
    return sqlite3.connect("users.db")

@app.route("/signup", methods = ["POST"])
#----------event handler for the signup page,links sign up page to user database -----------
def signup():
    data =  request.get_json()
    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({"error": "Missing username or password"}), 400

    password_hash = generate_password_hash(password)

    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users(username, password_hash) VALUES (?,?)",
            (username, password_hash)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error":"Username already exists"}), 409
    finally:
        conn.close()

    return jsonify({"message":"New user"}), 201
# ---------- login lockout: 3 wrong passwords, then 30 seconds with no logins for that username ----------
MAX_ATTEMPTS = 3
LOCKOUT_SECONDS = 30
FORGET_AFTER = 600            # one or two old wrong passwords are forgotten after 10 minutes
failed_logins = {}            # username -> {"count": wrong passwords so far, "last attemmpt": time.monotonic() of last attempt}
failed_lock = threading.Lock()

def seconds_locked(username):
    """Seconds left on this username's cooldown, or 0 if it may try to log in. Call with failed_lock held."""
    entry = failed_logins.get(username)
    if entry is None:
        return 0
    age = time.monotonic() - entry["last"]
    if entry["count"] >= MAX_ATTEMPTS:
        if age < LOCKOUT_SECONDS:
            return math.ceil(LOCKOUT_SECONDS - age)
        del failed_logins[username]          # cooldown is over, start fresh with 3 new attempts
        return 0
    if age >= FORGET_AFTER:
        del failed_logins[username]
    return 0
def locked_response(seconds):
    return jsonify({
        "error": "Too many failed attempts. Try again in " + str(seconds) + " seconds.",
        "locked_seconds": seconds
    }), 429


#------Event Handler for Logging in, links  login psg to user database----------
@app.route("/login",methods =["POST"])
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Send the data as JSON"}), 400
    username = data.get("username")
    password = data.get("password")
    
    if not isinstance(username, str) or not isinstance(password, str) or not username or not password:
        return jsonify({"error": "Missing username or password"}), 400

    # locked out? refuse before even looking at the password, so a correct one does not get in early either
    with failed_lock:
        wait = seconds_locked(username)
    if wait:
        return locked_response(wait)

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT password_hash FROM users WHERE username = ?",(username,))
    row = cursor.fetchone()
    conn.close()

    if row and check_password_hash(row[0],password):
        with failed_lock:
            failed_logins.pop(username, None)        # a good login wipes the wrong-password count
        return jsonify({"message":"Login success"}), 200
    
    # wrong username or password (the same answer for both, so nobody can tell which usernames exist)
    with failed_lock:
        now = time.monotonic()
        if len(failed_logins) > 1000:                # keep the list from       growing forever
            for name in [n for n, e in failed_logins.items() if now - e["last"] > FORGET_AFTER]:
                del failed_logins[name]
        entry = failed_logins.setdefault(username, {"count": 0, "last": now})   
        entry["count"] = entry["count"] + 1
        entry["last"] = now 
        count = entry["count"]

    if count >= MAX_ATTEMPTS:
        return locked_response(LOCKOUT_SECONDS)
    return jsonify({"error": "Invalid credentials", "attempts_left": MAX_ATTEMPTS - count}), 401




def get_plant_db():
    return sqlite3.connect("plant_data.db")
#----------Event handler for saving captured data to the plant data-------
@app.route("/add_plant_data", methods=["POST"])
def save_plant_data():
    data = request.get_json()

    site = data.get("site")
    crop = data.get("crop") 
    date = data.get("date")
    variety = data.get("variety")
    treatment = data.get("treatment")
    observer = data.get("observer")
    week = data.get("week")
    ph = data.get("ph")
    temperature = data.get("temperature")
    humidity = data.get("humidity")
    soil_type = data.get("soil_type")
    nitrate = data.get("nitrate")
    location = data.get("location")
    notes = data.get("notes")
    plots = data.get("plots")

    if not site or not crop or not treatment or not plots or not soil_type or not location:
        return jsonify({"error": "Missing required fields"}), 400

    conn = get_plant_db()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO soil_data(site, week, crop, date, soil_type, treatment, temperature, humidity, ph, nitrate, location) VALUES(?,?,?,?,?,?,?,?,?,?,?)",(site, week, crop, date, soil_type, treatment, temperature, humidity, ph, nitrate, location))
        soil_id = cursor.lastrowid
        for plot in plots:
            cursor.execute(
                """INSERT INTO plant_data(
                site, crop, date, variety, treatment, observer, week, plot, height, leaf_count, fresh_weight, dry_weight, root_length, yield_kg, disease_pct, notes, soil_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",(site, crop, date, variety, treatment, observer, week, plot.get("plot"),plot.get("height"),plot.get("leaf_count"),plot.get("fresh_weight"),plot.get("dry_weight"),plot.get("root_length"),plot.get("yield_kg"),plot.get("disease_pct"),notes,soil_id)
            )
        conn.commit()
    except sqlite3.Error as e:
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()    
    return jsonify({"message": "Plant data saved successfully"}), 201

#--------RETRIEVE DATA FROM THE PLANT DATA BASE---------
@app.route("/get_plant_data", methods=["GET"])
def get_plant_data():
     conn = get_plant_db()
     conn.row_factory = sqlite3.Row
     cursor = conn.cursor() 
     cursor.execute("SELECT * FROM plant_data")
     rows = cursor.fetchall()   
     conn.close()

     results = [dict(row) for row in rows]
     return jsonify({"plant_data": results}), 200
@app.route("/get_soil_data",methods=["GET"])

#--------RETRIEVE SOIL DATA FROM PLANT DATABASE (SOIL AND PLANT ARE LINKED BY A FOREIGN KEY)-----------
def get_soil_data():
    conn= get_plant_db()
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM soil_data").fetchall()
    conn.close()
    return jsonify({"soil_data":[dict(row) for row in rows]}),200
if __name__ == "__main__":
    app.run(debug=True)



