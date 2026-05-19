from flask import Flask, render_template, jsonify, send_file
import requests
import numpy as np
from sklearn.linear_model import LinearRegression
from datetime import datetime
import io

app = Flask(
    __name__,
    template_folder="app/templates",
    static_folder="app/static"
)


CHANNEL_ID = "3106110"
READ_API_KEY = "WZ7UP73UDMP24Y7Y"

FIELDS = {
    "co2": 1,
    "nh4": 2,
    "alcohol": 3,
    "acetone": 4,
    "co": 5,
    "lpg": 6,
    "temperature": 7
}

DANGER_LIMITS = {
    "co2": 1000,
    "nh4": 500,
    "alcohol": 300,
    "acetone": 200,
    "co": 50,
    "lpg": 400,
    "temperature": 50
}

BASE_URL = f"https://api.thingspeak.com/channels/{CHANNEL_ID}/feeds.json"

def fetch_feeds(results=10):
    try:
        r = requests.get(
            BASE_URL,
            params={"api_key": READ_API_KEY, "results": results},
            timeout=5
        )
        data = r.json().get("feeds", [])
        return data
    except Exception as e:
        print("ThingSpeak Error:", e)
        return []

def safe_float(v):
    try:
        return round(float(v), 2)
    except:
        return 0.0


def fetch_data(results=10):
    try:
        params = {
            "api_key": READ_API_KEY,
            "results": results
        }
        r = requests.get(BASE_URL, params=params, timeout=5)
        data = r.json()

        # If ThingSpeak not updating, still return last stored feeds
        feeds = data.get("feeds", [])
        return feeds if feeds else []

    except Exception as e:
        print("ThingSpeak fetch error:", e)
        return []



@app.route("/")
def home():
    return render_template("index.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


@app.route("/api/live")
def live_data():
    feeds = fetch_feeds(10)
    if not feeds:
        return jsonify({"error": "No data"})

    latest = feeds[-1]
    values = {}
    danger = False

    for name, field in FIELDS.items():
        val = safe_float(latest.get(f"field{field}"))
        values[name] = val
        if val > DANGER_LIMITS[name]:
            danger = True

    return jsonify({
        "values": values,
        "danger": danger,
        "time": latest.get("created_at")
    })


@app.route("/api/graph/<sensor>")
def graph(sensor):
    feeds = fetch_data(10)
    field = FIELDS.get(sensor)

    labels = []
    data = []

    for i, f in enumerate(feeds):
        try:
            v = float(f.get(f"field{field}", 0))
            if np.isfinite(v):
                data.append(v)
                labels.append(f"T{i+1}")
        except:
            continue

    return jsonify({
        "labels": labels,
        "data": data
    })


@app.route("/api/predict/<sensor>")
def ai_predict(sensor):
    feeds = fetch_data(10)
    field = FIELDS.get(sensor)

    if not field:
        return jsonify({"prediction": "Invalid sensor"})

    values = []

    for f in feeds:
        try:
            v = float(f.get(f"field{field}", 0))
            if np.isfinite(v) and v < 1e6:   
                values.append(v)
        except:
            continue


    if len(values) < 2:
        return jsonify({"prediction": round(values[-1], 2) if values else 0})

    y = np.array(values)
    X = np.arange(len(y)).reshape(-1, 1)

    model = LinearRegression()
    model.fit(X, y)

    future = model.predict([[len(y)]])[0]

    
    future = max(0, min(float(future), 1e6))

    return jsonify({
        "prediction": round(future, 2)
    })


@app.route("/api/report/pdf")
def generate_pdf():
    feeds = fetch_feeds(10)

    text = "AIR QUALITY REPORT\n\n"
    text += f"Generated: {datetime.now()}\n\n"

    for name, field in FIELDS.items():
        values = [safe_float(f.get(f"field{field}")) for f in feeds]
        if values:
            text += f"{name.upper()} : Latest = {values[-1]}\n"

    pdf = io.BytesIO()
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(pdf, pagesize=A4)
    y = 800
    for line in text.split("\n"):
        c.drawString(40, y, line)
        y -= 15

    c.save()
    pdf.seek(0)

    return send_file(pdf, download_name="sensor_report.pdf", as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True)
