import streamlit as st
import pandas as pd
import plotly.express as px
import folium
from streamlit_folium import st_folium
from datetime import datetime
from dotenv import load_dotenv
import os

import db
import api_services
import demo_data

load_dotenv()
st.set_page_config(page_title="Smart Traffic Management", layout="wide", page_icon="🚦")

try:
    db.init_db()
    demo_data.seed_demo_data_if_empty(db)
except Exception as exc:
    st.error(f"Database initialization error: {exc}")

ISLAMABAD = [33.6844, 73.0479]


def base_map(location=ISLAMABAD, zoom=12):
    m = folium.Map(location=location, zoom_start=zoom, tiles="OpenStreetMap")
    return m


def add_accidents(m, accidents):
    for a in accidents:
        color = {"high": "red", "medium": "orange", "low": "gold"}.get(a["severity"], "blue")
        folium.Marker(
            [a["lat"], a["lon"]],
            popup=f"<b>{a['location']}</b><br>{a['description']}<br>Severity: {a['severity']}<br>Status: {a['status']}",
            tooltip=f"ACCIDENT — {a['severity'].upper()} — {a['status'].upper()}",
            icon=folium.Icon(color=color, icon="warning-sign", prefix="glyphicon")
        ).add_to(m)


def dashboard():
    st.title("🚦 Smart Traffic Management & Accident Monitoring")
    traffic = db.get_traffic_records()
    accidents = db.get_accidents()
    active = sum(1 for a in accidents if a["status"] == "active")
    congested = sum(1 for r in traffic if r["congestion"] == "heavy")
    clear = sum(1 for r in traffic if r["congestion"] == "clear")
    avg_speed = round(sum(r["speed_kph"] for r in traffic) / len(traffic), 1) if traffic else 0

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Monitored Roads", len({r["road_name"] for r in traffic}))
    c2.metric("Active Incidents", active)
    c3.metric("Accident Reports", len(accidents))
    c4.metric("Congested Roads", congested)
    c5.metric("Clear Roads", clear)
    c6.metric("Average Speed", f"{avg_speed} km/h")

    left, right = st.columns([1, 2])
    with left:
        weather = api_services.get_weather(*ISLAMABAD)
        st.subheader("🌤 Current Weather — Islamabad")
        if weather["source"] == "DEMO DATA":
            st.caption(weather["label"])
        w = weather["data"]
        st.metric("Temperature", f"{w.get('temperature_2m', 'N/A')} °C")
        st.metric("Humidity", f"{w.get('relative_humidity_2m', 'N/A')} %")
        st.metric("Wind", f"{w.get('wind_speed_10m', 'N/A')} km/h")

        counts = pd.Series([r["congestion"] for r in traffic]).value_counts().reset_index()
        counts.columns = ["Congestion", "Roads"]
        fig = px.pie(counts, names="Congestion", values="Roads", hole=0.45,
                     title="Congestion Overview", color_discrete_map={"clear":"#2ca02c","moderate":"#ffbf00","heavy":"#d62728"})
        st.plotly_chart(fig, use_container_width=True)

    with right:
        dnotifier_status = api_services.get_dnotifier_status()
        st.subheader("DNotifier Status")
        if dnotifier_status["source"] == "DEMO DATA":
            st.caption(dnotifier_status["label"])
            st.info(dnotifier_status["message"])
        elif dnotifier_status["connected"]:
            st.success(dnotifier_status["message"])
            st.caption("AI features: " + ("Enabled" if dnotifier_status["ai_enabled"] else "Not enabled for this project"))

        st.subheader("Recent Incidents")
        if accidents:
            recent = pd.DataFrame(accidents[:5])[['location','severity','status','reported_at','description']]
            st.dataframe(recent, use_container_width=True, hide_index=True)
        else:
            st.info("No incidents reported yet.")


def live_traffic():
    st.title("🗺 Live Traffic Map")
    tomtom = api_services.get_tomtom_traffic(*ISLAMABAD)
    if tomtom["source"] == "DEMO DATA":
        st.warning("**DEMO DATA** — Showing simulated traffic; TOMTOM_API_KEY is missing or live traffic is unavailable")
    else:
        st.success(tomtom["label"])

    traffic = db.get_traffic_records()
    accidents = db.get_accidents()
    m = base_map()
    colors = {"clear": "green", "moderate": "orange", "heavy": "red"}
    for r in traffic:
        folium.CircleMarker(
            [r["lat"], r["lon"]], radius=9, color=colors.get(r["congestion"], "blue"),
            fill=True, fill_opacity=0.85,
            popup=folium.Popup(f"<b>{r['road_name']}</b><br>DEMO DATA: {r['congestion'].title()}<br>Speed: {r['speed_kph']} km/h<br>Volume: {r['volume']} vehicles", max_width=250),
            tooltip=f"{r['road_name']} — {r['congestion'].title()}"
        ).add_to(m)
    add_accidents(m, accidents)
    st_folium(m, width=None, height=580)


def accident_monitoring():
    st.title("🚨 Accident Monitoring")
    roads = demo_data.ROADS
    with st.form("accident_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        road_names = [r["name"] for r in roads]
        location = col1.selectbox("Known location", road_names)
        severity = col2.selectbox("Severity", ["low", "medium", "high"])
        selected = next(r for r in roads if r["name"] == location)
        lat = col1.number_input("Latitude", value=float(selected["lat"]), format="%.6f")
        lon = col2.number_input("Longitude", value=float(selected["lon"]), format="%.6f")
        description = st.text_area("Description", placeholder="Describe vehicles, injuries, lane blockage...")
        manual_time = st.checkbox("Set a manual report time", value=False)
        reported_at = datetime.now().isoformat(timespec="minutes")
        if manual_time:
            date = st.date_input("Date")
            time = st.time_input("Time")
            reported_at = datetime.combine(date, time).isoformat(timespec="minutes")
        submitted = st.form_submit_button("Submit Accident Report", use_container_width=True)

    if submitted:
        if not description.strip():
            st.warning("Please enter a description.")
        else:
            result = db.insert_accident(location, lat, lon, description.strip(), severity, "active", reported_at)
            if result:
                st.success("Accident report saved successfully.")
                st.rerun()
            else:
                st.error("Could not save the accident report.")

    f1, f2 = st.columns(2)
    severity_filter = f1.selectbox("Filter severity", ["All", "low", "medium", "high"])
    status_filter = f2.selectbox("Filter status", ["All", "active", "resolved", "under review"])
    accidents = db.get_accidents(severity_filter, status_filter)

    if accidents:
        df = pd.DataFrame(accidents)
        st.dataframe(df[['id','location','description','severity','status','reported_at','lat','lon']], use_container_width=True, hide_index=True)
        m = base_map(zoom=11)
        add_accidents(m, accidents)
        st_folium(m, width=None, height=380)
    else:
        st.info("No accident reports match the selected filters.")


def traffic_analytics():
    st.title("📊 Traffic Analytics")
    records = db.get_traffic_records()
    accidents = db.get_accidents()
    if not records:
        records = demo_data.generate_demo_traffic()

    df = pd.DataFrame(records)
    dates = pd.date_range(end=datetime.now(), periods=7, freq="D")
    traffic_volume = pd.DataFrame({"Day": [d.strftime("%a") for d in dates],
                                   "Volume": [820, 960, 790, 1120, 1250, 1040, 1180]})

    c1, c2 = st.columns(2)
    fig = px.line(traffic_volume, x="Day", y="Volume", markers=True, title="Daily Traffic Volume — DEMO DATA")
    c1.plotly_chart(fig, use_container_width=True)
    fig2 = px.bar(traffic_volume, x="Day", y="Volume", title="Weekly Traffic Trend — DEMO DATA",
                  color="Volume", color_continuous_scale="Reds")
    c2.plotly_chart(fig2, use_container_width=True)

    c3, c4 = st.columns(2)
    sev = pd.DataFrame(accidents)["severity"].value_counts().reset_index() if accidents else pd.DataFrame({"severity":["low","medium","high"],"count":[1,1,1]})
    if "count" not in sev.columns:
        sev.columns = ["severity", "count"]
    fig3 = px.pie(sev, names="severity", values="count", title="Accident Severity Breakdown")
    c3.plotly_chart(fig3, use_container_width=True)

    fig4 = px.bar(df.sort_values("speed_kph"), x="road_name", y="speed_kph", color="congestion",
                  title="Road-wise Speed / Congestion Comparison", labels={"speed_kph":"Speed (km/h)", "road_name":"Road"},
                  color_discrete_map={"clear":"green","moderate":"orange","heavy":"red"})
    c4.plotly_chart(fig4, use_container_width=True)


def route_finder():
    st.title("🧭 Route Finder")
    road_options = {r["name"]: (r["lat"], r["lon"]) for r in demo_data.ROADS}
    c1, c2 = st.columns(2)
    start_name = c1.selectbox("Start", list(road_options), index=1)
    end_name = c2.selectbox("Destination", list(road_options), index=2)
    st.caption("OSRM provides shortest-path routing, not live-traffic-aware routing")

    if st.button("Find Route", type="primary"):
        start, end = road_options[start_name], road_options[end_name]
        route = api_services.get_route(start, end)
        st.caption(route["label"])
        if route["source"] == "DEMO DATA":
            st.info("DEMO DATA — Could not retrieve a live OSRM route")
        m = base_map([(start[0]+end[0])/2, (start[1]+end[1])/2], 12)
        folium.Marker(start, tooltip=f"Start: {start_name}", icon=folium.Icon(color="green", icon="play")).add_to(m)
        folium.Marker(end, tooltip=f"Destination: {end_name}", icon=folium.Icon(color="red", icon="stop")).add_to(m)
        coords = route["geometry"]["coordinates"]
        folium.PolyLine([(lat, lon) for lon, lat in coords], color="blue", weight=5).add_to(m)
        st_folium(m, width=None, height=480)
        k1, k2 = st.columns(2)
        k1.metric("Distance", f"{route['distance_km']:.1f} km")
        k2.metric("Estimated Duration", f"{route['duration_min']:.0f} min")
    else:
        m = base_map()
        st_folium(m, width=None, height=480)


def admin_panel():
    st.title("🔐 Admin Panel")
    password = st.text_input("Administrator password", type="password")
    expected = os.getenv("ADMIN_PASSWORD", "admin123")
    if password != expected:
        st.warning("Enter the admin password to manage incident statuses.")
        return

    st.success("Admin access granted")
    accidents = db.get_accidents()
    if not accidents:
        st.info("No accidents to manage.")
        return
    for acc in accidents:
        c1, c2, c3, c4 = st.columns([2, 3, 2, 1])
        c1.write(f"#{acc['id']} — {acc['location']}")
        c2.write(acc['description'])
        status = c3.selectbox("Status", ["active", "under review", "resolved"],
                              index=["active", "under review", "resolved"].index(acc["status"])
                              if acc["status"] in ["active", "under review", "resolved"] else 0,
                              key=f"status_{acc['id']}")
        if c4.button("Update", key=f"update_{acc['id']}"):
            if db.update_accident_status(acc['id'], status):
                st.success(f"Updated incident #{acc['id']} to {status}")
                st.rerun()
            else:
                st.error("Could not update incident status.")


st.sidebar.title("Traffic Control")
page = st.sidebar.radio("Navigation", ["Dashboard", "Live Traffic Map", "Accident Monitoring",
                                        "Traffic Analytics", "Route Finder", "Admin Panel"])

pages = {
    "Dashboard": dashboard,
    "Live Traffic Map": live_traffic,
    "Accident Monitoring": accident_monitoring,
    "Traffic Analytics": traffic_analytics,
    "Route Finder": route_finder,
    "Admin Panel": admin_panel,
}
try:
    pages[page]()
except Exception as exc:
    st.error(f"Page error: {exc}")
