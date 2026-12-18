# Smart Traffic Management & Accident Monitoring System

A complete Streamlit hackathon MVP for Islamabad traffic monitoring, accident reporting, analytics, route planning, and administration.

## Python 3.14 setup (Windows)

```powershell
cd C:\Users\UA\OneDrive\Desktop\DN-project
py -3.14 -m pip install --upgrade pip
py -3.14 -m pip install -r requirements.txt
Copy-Item .env.example .env
py -3.14 -m streamlit run app.py
```

Open `http://localhost:8501`.

## Optional API keys

Edit `.env`:

```text
TOMTOM_API_KEY=
GEMINI_API_KEY=
ADMIN_PASSWORD=admin123
```

- No API keys: demo data is shown and clearly labeled.
- TomTom: enables live incident/traffic details when supported.
- Gemini: enables AI-generated summaries.
- Open-Meteo: public weather API, with demo fallback.
- OSRM: public shortest-path routing API, with demo fallback.

OSRM provides shortest-path routing, not live-traffic-aware routing.

## Included pages

- Dashboard: KPIs, weather, congestion chart, recent incidents
- Live Traffic Map: traffic markers, accidents, and demo/live labeling
- Accident Monitoring: report form, filters, SQLite storage, map
- Traffic Analytics: Plotly volume, trend, severity, and road charts
- Route Finder: OSRM route distance, duration, and polyline
- Admin Panel: password-protected status updates

## Data

SQLite database: `smart_traffic.db`.

Demo records are inserted automatically on the first run. The app is usable with no internet, API keys, or external services.
