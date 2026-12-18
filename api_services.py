import os
import requests
import asyncio
import sys
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
ISLAMABAD = (33.6844, 73.0479)


def get_dnotifier_credentials():
    app_id = os.getenv("DNOTIFIER_APP_ID")
    app_secret = os.getenv("DNOTIFIER_APP_SECRET")

    try:
        app_id = app_id or st.secrets.get("DNOTIFIER_APP_ID", None)
        app_secret = app_secret or st.secrets.get("DNOTIFIER_APP_SECRET", None)
    except Exception:
        pass

    return app_id, app_secret


def get_dnotifier_status():
    """Connect to DNotifier with server-side credentials and return connection status."""
    app_id, app_secret = get_dnotifier_credentials()
    app_id = (app_id or "").strip()
    secret = (app_secret or "").strip()

    if not app_id or not secret:
        return {
            "source": "DEMO DATA",
            "label": "DNotifier demo status — credentials not configured",
            "connected": False,
            "ai_enabled": False,
            "message": "DEMO DATA: DNOTIFIER_APP_ID and DNOTIFIER_APP_SECRET are required.",
        }

    async def check_status():
        try:
            from dnotifier import DNotifier

            notifier = DNotifier(
                app_id=app_id,
                secret=secret,
                transport="http",
                user_id="smart-traffic-dashboard",
            )
            await notifier.connect()
            return {
                "source": "DNOTIFIER",
                "label": "DNotifier connection status",
                "connected": True,
                "ai_enabled": bool(getattr(notifier, "ai_enabled", False)),
                "message": "Connected to DNotifier.",
            }
        finally:
            if "notifier" in locals():
                try:
                    await notifier.disconnect()
                except Exception as disconnect_error:
                    print(f"DNotifier disconnect error: {disconnect_error}", file=sys.stderr)

    try:
        return asyncio.run(check_status())
    except Exception as error:
        print(f"DNotifier API error: {error}", file=sys.stderr)
        return {
            "source": "DEMO DATA",
            "label": "DNotifier demo status — API unavailable",
            "connected": False,
            "ai_enabled": False,
            "message": f"DEMO DATA: DNotifier unavailable ({error}).",
        }


def get_tomtom_traffic(lat, lon):
    key = os.getenv("TOMTOM_API_KEY", "").strip()
    if not key:
        return {"source": "DEMO DATA", "label": "DEMO DATA — add TOMTOM_API_KEY to use live traffic", "data": []}
    try:
        url = f"https://api.tomtom.com/traffic/services/5/incidentDetails?key={key}&bbox={lon-0.1},{lat-0.1},{lon+0.1},{lat+0.1}&fields={{incidents{{type,geometry{{type,coordinates}},properties{{id,iconCategory,magnitudeOfDelay,from,to,length,delay}}}}}}"
        response = requests.get(url, timeout=8)
        response.raise_for_status()
        payload = response.json()
        incidents = payload.get("incidents", [])
        if not incidents:
            return {"source": "TOMTOM", "label": "TomTom Traffic API", "data": []}
        return {"source": "TOMTOM", "label": "Live TomTom Traffic API", "data": incidents}
    except Exception:
        return {"source": "DEMO DATA", "label": "DEMO DATA — TomTom unavailable", "data": []}


def get_weather(lat=33.6844, lon=73.0479):
    try:
        response = requests.get("https://api.open-meteo.com/v1/forecast", params={
            "latitude": lat, "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m"
        }, timeout=8)
        response.raise_for_status()
        current = response.json().get("current", {})
        if not current:
            raise ValueError("No weather data")
        return {"source": "OPEN-METEO", "label": "Open-Meteo Weather", "data": current}
    except Exception:
        return {"source": "DEMO DATA", "label": "DEMO DATA — weather unavailable",
                "data": {"temperature_2m": 19.0, "relative_humidity_2m": 55,
                         "weather_code": 1, "wind_speed_10m": 8.0}}


def get_route(start, end):
    try:
        coords = f"{start[1]},{start[0]};{end[1]},{end[0]}"
        response = requests.get(f"https://router.project-osrm.org/route/v1/driving/{coords}",
                                params={"overview": "full", "geometries": "geojson"}, timeout=10)
        response.raise_for_status()
        payload = response.json()
        if payload.get("code") != "Ok" or not payload.get("routes"):
            raise ValueError("No route found")
        route = payload["routes"][0]
        return {"source": "OSRM", "label": "OSRM shortest-path route",
                "distance_km": route["distance"] / 1000,
                "duration_min": route["duration"] / 60,
                "geometry": route["geometry"]}
    except Exception:
        return {"source": "DEMO DATA", "label": "DEMO DATA — route unavailable",
                "distance_km": 0.0, "duration_min": 0.0,
                "geometry": {"type": "LineString", "coordinates": [[start[1], start[0]], [end[1], end[0]]]}}


def get_gemini_summary(text):
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        return "DEMO DATA: No GEMINI_API_KEY configured. Summary unavailable; add the key to enable Gemini-powered incident summaries."
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={key}"
        response = requests.post(url, json={"contents": [{"parts": [{"text": text}]}]}, timeout=12)
        response.raise_for_status()
        result = response.json()
        return result["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return "DEMO DATA: Gemini summary unavailable due to an API or configuration error."
