
from flask import Flask, render_template, request, redirect, url_for
import sqlite3
from datetime import datetime

app = Flask(__name__)

DATABASE = "aquasense.db"


# Database initialization
def init_db():
    conn = sqlite3.connect(DATABASE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS water_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sample_name TEXT,
            ph REAL,
            turbidity REAL,
            hardness REAL,
            result TEXT,
            date TEXT
        )
    """)
    conn.commit()
    conn.close()


# Water quality analysis
def analyze_water(ph, turbidity, hardness):

    parameters = {
        "pH": {
            "value": ph,
            "unit": "",
            "acceptable": "6.5 - 8.5",
            "status": "Acceptable" if 6.5 <= ph <= 8.5 else "Outside Limits"
        },
        "Turbidity": {
            "value": turbidity,
            "unit": "NTU",
            "acceptable": "Up to 1 NTU",
            "status": (
                "Acceptable" if turbidity <= 1
                else "Permissible" if turbidity <= 5
                else "Outside Limits"
            )
        },
        "Hardness": {
            "value": hardness,
            "unit": "mg/L",
            "acceptable": "Up to 200 mg/L",
            "status": (
                "Acceptable" if hardness <= 200
                else "Permissible" if hardness <= 600
                else "Outside Limits"
            )
        }
    }

    if all(p["status"] == "Acceptable" for p in parameters.values()):
        overall = "Within Acceptable Limits"

    elif all(p["status"] != "Outside Limits" for p in parameters.values()):
        overall = "Within Permissible Limits"

    else:
        overall = "Not Meeting Standards"

    return overall, parameters


# Home page
@app.route("/", methods=["GET", "POST"])
def home():

    result = None
    parameters = None
    error = None

    if request.method == "POST":
        try:
            sample_name = request.form["sample_name"].strip()
            ph = float(request.form["ph"])
            turbidity = float(request.form["turbidity"])
            hardness = float(request.form["hardness"])

            if not sample_name:
                raise ValueError("Enter a sample name.")

            if not (
                0 <= ph <= 14
                and 0 <= turbidity <= 1000
                and 0 <= hardness <= 2000
            ):
                raise ValueError("Please enter valid readings.")

            result, parameters = analyze_water(
                ph, turbidity, hardness
            )

            conn = sqlite3.connect(DATABASE)

            conn.execute("""
                INSERT INTO water_tests
                (sample_name, ph, turbidity, hardness, result, date)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                sample_name,
                ph,
                turbidity,
                hardness,
                result,
                datetime.now().strftime("%d-%m-%Y %H:%M")
            ))

            conn.commit()
            conn.close()

        except ValueError as e:
            error = str(e)

        except Exception as e:
            error = "Something went wrong: " + str(e)

    return render_template(
        "index.html",
        result=result,
        parameters=parameters,
        error=error
    )


# History page
@app.route("/history")
def history():

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    records = conn.execute(
        "SELECT * FROM water_tests ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template(
        "history.html",
        records=records
    )


# Initialize database when the application starts
init_db()

if __name__ == "__main__":
    app.run(debug=True)
