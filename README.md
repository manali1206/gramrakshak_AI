# AI GramRakshak — Rural Intelligence Platform

A single-page, offline-first web dashboard combining four rural-support tools, built for the AI Festival.

| Module | What it does |
|---|---|
| 🌾 Crop Disease Detection | Upload a leaf photo → color/texture heuristic screens for blight, deficiency, or pest damage |
| 🚨 Disaster Alerts | Enter a village name → rule-based risk assessment for floods, heatwaves, storms |
| 💧 Water Quality Monitoring | Enter pH / TDS / turbidity / chlorine → BIS/WHO-referenced safety scoring |
| 🏥 Health Symptom Checker | Select symptoms → rule-based triage with urgency level (not a diagnosis) |

## Quick start

```bash
cd gramrakshak
pip install -r requirements.txt
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

No internet connection or API keys are required — every module works fully offline out of the box.

## Optional: live weather data

By default the Disaster Alerts module uses realistic simulated weather readings so it works offline.
To use live data, get a free API key from [OpenWeatherMap](https://openweathermap.org/api) and run:

```bash
export OPENWEATHER_API_KEY="your_key_here"   # Windows: set OPENWEATHER_API_KEY=your_key_here
python app.py
```

## Project structure

```
gramrakshak/
├── app.py                  # Flask backend — all 4 module APIs
├── requirements.txt
├── templates/
│   └── index.html          # Single-page dashboard
└── static/
    ├── css/style.css       # Design system
    └── js/script.js        # Fetch calls + rendering
```

## How each module works (and how to upgrade it)

**Crop Disease Detection** — currently uses a color-distribution heuristic
(`analyze_leaf_image()` in `app.py`) that classifies leaf photos by the
proportion of green/yellow/brown/dark pixels. This runs with zero downloads
so the demo works anywhere. To upgrade to a real trained model: swap the
body of `analyze_leaf_image()` for a call to a fine-tuned image classifier
(e.g. a MobileNetV2 fine-tuned on the public PlantVillage dataset using
TensorFlow/Keras or PyTorch), keeping the same return shape.

**Disaster Alerts** — rule-based thresholds over rainfall, temperature,
wind, and humidity (`assess_disaster_risk()`). Swap `get_weather_reading()`
for any live weather API of your choice (IMD, OpenWeatherMap, etc.).

**Water Quality** — thresholds approximate BIS (IS 10500:2012) and WHO
drinking-water guidelines, simplified for village-level screening
(`assess_water_quality()`). Wire this to a real IoT sensor by POSTing its
readings to `/api/water-quality` instead of the manual form.

**Health Symptom Checker** — simple rule/overlap matching against common
symptom clusters (`SYMPTOM_RULES`). This is a screening aid only, not a
diagnostic tool; the UI and API both carry an explicit medical disclaimer.

## Notes for judges / demo

- Everything runs locally — no cloud calls, no API keys needed for a full demo.
- All four modules are backed by real, working logic (not mocked UI) — try
  different leaf photos, village names, and sensor values to see the
  responses change accordingly.
- The architecture is intentionally modular: each module is an independent
  Flask route, so any one of them can be swapped for a production-grade
  trained model or live data feed without touching the others.
