"""
AI GramRakshak - Rural Intelligence Platform
==============================================
A single Flask application combining four rural-support modules:
  1. Crop Disease Detection (image heuristic analysis)
  2. Disaster Alerts (weather-based risk rules)
  3. Water Quality Monitoring (sensor-reading rules, BIS/WHO reference ranges)
  4. Health Symptom Checker (rule-based triage, not a diagnosis)

Run with:  python app.py
Then open: http://127.0.0.1:5000
"""
import sqlite3
import csv
from flask import Response
import os
import io
import json
import math
import random
import statistics
from datetime import datetime

from flask import Flask, request, jsonify, render_template
from PIL import Image
from database import create_tables
from flask import session, redirect

app = Flask(__name__)
app.secret_key="gramrakshak123"
create_tables()
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # 8 MB upload cap

# Optional: set this env var to enable live weather data.
# Without it, the disaster module runs on realistic simulated readings
# so the demo works fully offline.
OPENWEATHER_API_KEY = os.environ.get("OPENWEATHER_API_KEY", "")


# ---------------------------------------------------------------------------
# 1. CROP DISEASE DETECTION
# ---------------------------------------------------------------------------
# This uses a color/texture heuristic over the leaf image rather than a
# trained CNN, so it works with zero external dependencies or downloads.
# It is a genuine, functioning classifier for the demo, and the code is
# structured so a real trained model (TensorFlow/PyTorch, e.g. a fine-tuned
# MobileNet on PlantVillage) can be dropped in later by replacing
# `analyze_leaf_image()` with `model.predict(...)`.

CROP_ADVICE = {
    "Healthy": {
        "severity": "none",
        "advice": "Leaf looks healthy. Continue regular watering and monitor weekly.",
    },
    "Early Blight / Fungal Spotting": {
        "severity": "moderate",
        "advice": "Brown/yellow spotting detected. Remove affected leaves, improve air "
                   "circulation, and apply a copper-based or neem-oil fungicide spray "
                   "every 7-10 days.",
    },
    "Nutrient Deficiency (Nitrogen)": {
        "severity": "mild",
        "advice": "Pale/yellowing pattern detected, likely low nitrogen. Apply urea or "
                   "compost/manure top-dressing and recheck in 10 days.",
    },
    "Severe Blight / Necrosis": {
        "severity": "severe",
        "advice": "Large dark/dead patches detected. Isolate or remove the plant if "
                   "possible, disinfect tools between plants, and consult your local "
                   "Krishi Vigyan Kendra (KVK) immediately.",
    },
    "Possible Pest Damage": {
        "severity": "moderate",
        "advice": "Irregular patchy texture detected, consistent with pest feeding. "
                   "Inspect the underside of leaves for insects and consider a "
                   "neem-based pesticide.",
    },
}


def analyze_leaf_image(img: Image.Image) -> dict:
    """Heuristic leaf-health analysis using pixel color distributions."""
    img = img.convert("RGB").resize((160, 160))
    pixels = list(img.getdata())
    n = len(pixels)

    green = yellow = brown = dark = other = 0
    for r, g, b in pixels:
        brightness = (r + g + b) / 3
        if g > r + 15 and g > b + 15 and brightness > 40:
            green += 1
        elif r > 150 and g > 120 and b < 110:
            yellow += 1
        elif 60 < r < 160 and 30 < g < 120 and b < 90 and r > g:
            brown += 1
        elif brightness < 45:
            dark += 1
        else:
            other += 1

    pct = lambda x: round(100 * x / n, 1)
    dist = {
        "green": pct(green),
        "yellow": pct(yellow),
        "brown": pct(brown),
        "dark_spots": pct(dark),
        "other": pct(other),
    }

    # Simple decision rules over the color distribution
    if dist["dark_spots"] > 18 or dist["brown"] > 28:
        label = "Severe Blight / Necrosis"
    elif dist["brown"] > 12:
        label = "Early Blight / Fungal Spotting"
    elif dist["yellow"] > 22:
        label = "Nutrient Deficiency (Nitrogen)"
    elif dist["other"] > 30:
        label = "Possible Pest Damage"
    elif dist["green"] > 55:
        label = "Healthy"
    else:
        label = "Early Blight / Fungal Spotting"

    confidence = min(97, max(62, round(dist.get("green", 0) if label == "Healthy"
                       else dist["brown"] + dist["dark_spots"] + dist["yellow"], 1) + 45))

    result = dict(CROP_ADVICE[label])
    result.update({
        "label": label,
        "confidence": confidence,
        "color_distribution": dist,
    })
    return result


@app.route("/api/crop-detect", methods=["POST"])
def crop_detect():
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded. Attach a leaf photo."}), 400
    file = request.files["image"]
    try:
        img = Image.open(io.BytesIO(file.read()))
    except Exception:
        return jsonify({"error": "Could not read image. Upload a JPG or PNG."}), 400

    result = analyze_leaf_image(img)
    conn = sqlite3.connect("gramrakshak.db")
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO crop_history
    (disease, confidence, severity, advice)
    VALUES (?,?,?,?)
    """,(
    result["label"],
    result["confidence"],
    result["severity"],
    result["advice"]
    ))

    conn.commit()
    conn.close()


    return jsonify(result)


# ---------------------------------------------------------------------------
# 2. DISASTER ALERTS
# ---------------------------------------------------------------------------
# If OPENWEATHER_API_KEY is set, live data is fetched. Otherwise a seeded
# simulation is used so the module remains fully demoable offline.

def get_weather_reading(village: str) -> dict:
    if OPENWEATHER_API_KEY:
        try:
            import urllib.request
            url = (
                "https://api.openweathermap.org/data/2.5/weather?q="
                f"{urllib.parse.quote(village)}&appid={OPENWEATHER_API_KEY}&units=metric"
            )
            with urllib.request.urlopen(url, timeout=5) as resp:
                data = json.loads(resp.read().decode())
            return {
                "rainfall_mm_24h": data.get("rain", {}).get("1h", 0) * 24,
                "temperature_c": data["main"]["temp"],
                "humidity_pct": data["main"]["humidity"],
                "wind_kmph": data["wind"]["speed"] * 3.6,
                "source": "live",
            }
        except Exception:
            pass  # fall through to simulation

    # Deterministic-ish simulation seeded by village name so repeat lookups
    # for the same village are stable within a session.
    seed = sum(ord(c) for c in village) + datetime.now().hour
    rng = random.Random(seed)
    return {
        "rainfall_mm_24h": round(rng.uniform(0, 140), 1),
        "temperature_c": round(rng.uniform(22, 44), 1),
        "humidity_pct": round(rng.uniform(30, 95), 1),
        "wind_kmph": round(rng.uniform(2, 55), 1),
        "source": "simulated (no OPENWEATHER_API_KEY set)",
    }


def assess_disaster_risk(reading: dict) -> dict:
    alerts = []

    if reading["rainfall_mm_24h"] > 100:
        alerts.append({"type": "Flood Risk", "level": "high",
                        "message": "Heavy rainfall (>100mm/24h). Move to higher ground if "
                                   "near a riverbank; avoid low-lying fields and roads."})
    elif reading["rainfall_mm_24h"] > 60:
        alerts.append({"type": "Flood Risk", "level": "moderate",
                        "message": "Elevated rainfall. Clear drainage channels and secure stored grain."})

    if reading["temperature_c"] > 42:
        alerts.append({"type": "Heatwave", "level": "high",
                        "message": "Extreme heat. Avoid fieldwork 11am-4pm, stay hydrated, "
                                   "check on elderly and children."})
    elif reading["temperature_c"] > 38:
        alerts.append({"type": "Heatwave", "level": "moderate",
                        "message": "High temperatures expected. Limit midday outdoor labor."})

    if reading["wind_kmph"] > 45:
        alerts.append({"type": "Storm / High Wind", "level": "high",
                        "message": "Strong winds detected. Secure loose roofing, livestock "
                                   "shelters, and standing crops where possible."})
    elif reading["wind_kmph"] > 30:
        alerts.append({"type": "Storm / High Wind", "level": "moderate",
                        "message": "Gusty conditions. Postpone spraying operations."})

    if reading["humidity_pct"] > 85 and reading["temperature_c"] > 25:
        alerts.append({"type": "Crop Fungal Risk", "level": "moderate",
                        "message": "High humidity + warmth favors fungal disease spread. "
                                   "Inspect crops closely over the next 48 hours."})

    if not alerts:
        alerts.append({"type": "All Clear", "level": "low",
                        "message": "No significant weather risk detected for the next 24 hours."})

    overall = "low"
    levels = [a["level"] for a in alerts]
    if "high" in levels:
        overall = "high"
    elif "moderate" in levels:
        overall = "moderate"

    return {"alerts": alerts, "overall_risk": overall}


@app.route("/api/disaster-alert", methods=["GET"])
def disaster_alert():
    village = request.args.get("village", "").strip() or "Unknown Village"
    reading = get_weather_reading(village)
    risk = assess_disaster_risk(reading)
    conn = sqlite3.connect("gramrakshak.db")
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO disaster_history
    (city,temperature,humidity,wind,risk)
    VALUES (?,?,?,?,?)
    """,(
    village,
    str(reading["temperature_c"]),
    str(reading["humidity_pct"]),
    str(reading["wind_kmph"]),
    risk["overall_risk"]
    ))

    conn.commit()
    conn.close()

    return jsonify({
    "village": village,
    "reading": reading,
    **risk,
    "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M")
    })
# ---------------------------------------------------------------------------
# 3. WATER QUALITY MONITORING
# ---------------------------------------------------------------------------
# Reference ranges approximate BIS (IS 10500:2012) / WHO drinking-water
# guidelines, simplified for a village-level screening tool.

def assess_water_quality(ph, tds, turbidity, chlorine):
    issues = []
    score = 100

    if ph < 6.5 or ph > 8.5:
        issues.append(f"pH {ph} is outside the safe range (6.5-8.5). "
                       f"{'Acidic' if ph < 6.5 else 'Alkaline'} water can affect health and pipes.")
        score -= 25
    if tds > 500:
        issues.append(f"Total Dissolved Solids ({tds} mg/L) exceed the 500 mg/L desirable limit; "
                       "consider filtration (RO/sand filter).")
        score -= 20
    if tds > 2000:
        issues.append("TDS is dangerously high (>2000 mg/L) — water may be unfit for drinking.")
        score -= 20
    if turbidity > 5:
        issues.append(f"Turbidity ({turbidity} NTU) exceeds the 5 NTU limit; water appears "
                       "cloudy and should be filtered or settled before use.")
        score -= 20
    if chlorine < 0.2:
        issues.append("Residual chlorine is low (<0.2 mg/L) — limited protection against "
                       "microbial contamination. Consider boiling drinking water.")
        score -= 15

    score = max(0, score)
    if score >= 85:
        status, color = "Safe", "safe"
    elif score >= 60:
        status, color = "Caution", "caution"
    else:
        status, color = "Unsafe", "unsafe"

    if not issues:
        issues.append("All tested parameters are within safe drinking-water limits.")

    return {"status": status, "level": color, "score": score, "issues": issues}


@app.route("/api/water-quality", methods=["POST"])
def water_quality():
    data = request.get_json(force=True, silent=True) or {}
    try:
        ph = float(data.get("ph"))
        tds = float(data.get("tds"))
        turbidity = float(data.get("turbidity"))
        chlorine = float(data.get("chlorine"))
    except (TypeError, ValueError):
        return jsonify({"error": "Provide numeric ph, tds, turbidity and chlorine values."}), 400

    result = assess_water_quality(ph, tds, turbidity, chlorine)
    conn = sqlite3.connect("gramrakshak.db")
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO water_history
    (ph,tds,turbidity,chlorine,status,score)
    VALUES (?,?,?,?,?,?)
    """,(
    ph,
    tds,
    turbidity,
    chlorine,
    result["status"],
    result["score"]
    ))

    conn.commit()
    conn.close()

    return jsonify(result)


# ---------------------------------------------------------------------------
# 4. HEALTH SYMPTOM CHECKER
# ---------------------------------------------------------------------------
# Rule-based triage only. This does NOT diagnose; it flags possible common
# conditions and urgency level, and always recommends professional care for
# anything beyond mild/self-limiting symptoms.

SYMPTOM_RULES = [
    {
        "match": {"fever", "chills", "body_ache", "headache"},
        "min_match": 3,
        "condition": "Possible Viral Fever / Flu",
        "urgency": "moderate",
        "advice": "Rest, fluids, and paracetamol for fever. See a doctor if fever exceeds "
                   "3 days or crosses 103°F.",
    },
    {
        "match": {"fever", "chills", "sweating", "body_ache"},
        "min_match": 3,
        "condition": "Possible Malaria (mosquito-borne) — get tested",
        "urgency": "high",
        "advice": "Cyclical fever with chills/sweating pattern can indicate malaria. "
                   "Visit the nearest PHC for a blood test as soon as possible.",
    },
    {
        "match": {"diarrhea", "vomiting", "stomach_pain"},
        "min_match": 2,
        "condition": "Possible Gastrointestinal Infection",
        "urgency": "moderate",
        "advice": "Use oral rehydration solution (ORS), avoid solid/oily food temporarily. "
                   "Seek care urgently if there is blood in stool or signs of dehydration.",
    },
    {
        "match": {"cough", "sore_throat", "runny_nose"},
        "min_match": 2,
        "condition": "Possible Common Cold / Upper Respiratory Infection",
        "urgency": "low",
        "advice": "Warm fluids, steam inhalation, rest. See a doctor if breathing becomes "
                   "difficult or symptoms persist beyond a week.",
    },
    {
        "match": {"cough", "breathlessness", "chest_pain"},
        "min_match": 2,
        "condition": "Possible Respiratory Distress",
        "urgency": "high",
        "advice": "Chest pain or breathlessness needs urgent medical attention — go to the "
                   "nearest hospital or call emergency services now.",
    },
    {
        "match": {"skin_rash", "itching"},
        "min_match": 2,
        "condition": "Possible Skin Allergy / Infection",
        "urgency": "low",
        "advice": "Keep the area clean and dry, avoid scratching. See a doctor if it spreads "
                   "or blisters.",
    },
]

URGENCY_RANK = {"low": 0, "moderate": 1, "high": 2}


@app.route("/api/health-check", methods=["POST"])
def health_check():
    data = request.get_json(force=True, silent=True) or {}
    symptoms = set(data.get("symptoms", []))
    if not symptoms:
        return jsonify({"error": "Select at least one symptom."}), 400

    matches = []
    for rule in SYMPTOM_RULES:
        overlap = symptoms & rule["match"]
        if len(overlap) >= rule["min_match"]:
            matches.append({
                "condition": rule["condition"],
                "urgency": rule["urgency"],
                "advice": rule["advice"],
                "matched_symptoms": sorted(overlap),
            })

    if not matches:
        matches.append({
            "condition": "No specific pattern matched",
            "urgency": "low",
            "advice": "Symptoms noted are non-specific. Monitor for 24-48 hours; consult a "
                       "health worker if they worsen or new symptoms appear.",
            "matched_symptoms": sorted(symptoms),
        })

    matches.sort(key=lambda m: URGENCY_RANK[m["urgency"]], reverse=True)
    overall_urgency = matches[0]["urgency"]
    conn = sqlite3.connect("gramrakshak.db")
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO health_history
    (prediction,advice)
    VALUES (?,?)
    """,(
    matches[0]["condition"],
    matches[0]["advice"]
    ))

    conn.commit()
    conn.close()


    return jsonify({
        "overall_urgency": overall_urgency,
        "possible_conditions": matches,
        "disclaimer": "This is an automated screening tool, not a medical diagnosis. "
                       "For emergencies, go to the nearest hospital or call 108 (India "
                       "national ambulance helpline).",
     })


# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


@app.route("/crop")
def crop():
    return render_template("crop.html")


@app.route("/disaster")
def disaster():
    return render_template("disaster.html")


@app.route("/water")
def water():
    return render_template("water.html")


@app.route("/health")
def health():
    return render_template("health.html")


@app.route("/about")
def about():
    return render_template("about.html")



@app.route("/contact", methods=["GET", "POST"])
def contact():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        message = request.form["message"]

        conn = sqlite3.connect("gramrakshak.db")
        cur = conn.cursor()

        cur.execute("""

        INSERT INTO contact_messages
        (name,email,message)

        VALUES(?,?,?)

        """,(name,email,message))

        conn.commit()
        conn.close()

        return render_template(
            "contact.html",
            success="Your message has been sent successfully!"
        )

    return render_template("contact.html")

@app.route("/admin", methods=["GET","POST"])
def admin():

    if request.method=="POST":

        username=request.form["username"]

        password=request.form["password"]

        if username=="admin" and password=="admin123":

            session["admin"]=True

            return redirect("/admin/history")

        return render_template(
            "admin_login.html",
            error="Invalid Username or Password"
        )

    return render_template("admin_login.html")

@app.route("/admin/history")
def admin_history():

    if "admin" not in session:
        return redirect("/admin")

    conn = sqlite3.connect("gramrakshak.db")
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM contact_messages")
    total_messages = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM crop_history")
    total_crop = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM water_history")
    total_water = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM health_history")
    total_health = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM disaster_history")
    total_disaster = cur.fetchone()[0]

    cur.execute("SELECT * FROM contact_messages ORDER BY id DESC")
    messages = cur.fetchall()

    cur.execute("SELECT * FROM crop_history ORDER BY id DESC")
    crop = cur.fetchall()

    cur.execute("SELECT * FROM water_history ORDER BY id DESC")
    water = cur.fetchall()

    cur.execute("SELECT * FROM health_history ORDER BY id DESC")
    health = cur.fetchall()

    cur.execute("SELECT * FROM disaster_history ORDER BY id DESC")
    disaster = cur.fetchall()

    conn.close()

    return render_template(
        "admin_history.html",
        total_messages=total_messages,
        total_crop=total_crop,
        total_water=total_water,
        total_health=total_health,
        total_disaster=total_disaster,
        messages=messages,
        crop=crop,
        water=water,
        health=health,
        disaster=disaster
    )

@app.route("/admin/delete/contact/<int:id>")
def delete_contact(id):

    if "admin" not in session:
        return redirect("/admin")

    conn = sqlite3.connect("gramrakshak.db")
    cur = conn.cursor()

    cur.execute(
        "DELETE FROM contact_messages WHERE id=?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect("/admin/history")

@app.route("/admin/export/contact")
def export_contact():

    if "admin" not in session:
        return redirect("/admin")

    conn = sqlite3.connect("gramrakshak.db")
    cur = conn.cursor()

    cur.execute("""
    SELECT name,email,message,created_at
    FROM contact_messages
    """)

    rows = cur.fetchall()

    conn.close()

    def generate():

        data = csv.writer(Echo())

        yield data.writerow([
            "Name",
            "Email",
            "Message",
            "Date"
        ])

        for row in rows:
            yield data.writerow(row)

    class Echo:
        def write(self, value):
            return value

    return Response(

        generate(),

        mimetype="text/csv",

        headers={

            "Content-Disposition":

            "attachment; filename=contact_messages.csv"

        }

    )    

@app.route("/admin/logout")
def logout():

    session.clear()

    return redirect("/")

    

if __name__ == "__main__":
    print("\n  AI GramRakshak running at http://127.0.0.1:5000\n")
    app.run(debug=True, host="0.0.0.0", port=5000)

