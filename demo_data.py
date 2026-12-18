from datetime import datetime, timedelta

ISLAMABAD = {"lat": 33.6844, "lon": 73.0479}

ROADS = [
    {"name": "Constitution Avenue", "lat": 33.7315, "lon": 73.0990, "congestion": "clear", "speed": 58, "volume": 620},
    {"name": "Jinnah Avenue", "lat": 33.7077, "lon": 73.0498, "congestion": "moderate", "speed": 38, "volume": 980},
    {"name": "Islamabad Expressway", "lat": 33.6269, "lon": 73.0963, "congestion": "heavy", "speed": 18, "volume": 1450},
    {"name": "Murree Road", "lat": 33.7032, "lon": 73.1010, "congestion": "moderate", "speed": 32, "volume": 1100},
    {"name": "Kashmir Highway", "lat": 33.6507, "lon": 73.0150, "congestion": "clear", "speed": 65, "volume": 760},
    {"name": "Srinagar Highway", "lat": 33.6977, "lon": 73.0278, "congestion": "heavy", "speed": 21, "volume": 1320},
    {"name": "Club Road", "lat": 33.6941, "lon": 73.0675, "congestion": "clear", "speed": 52, "volume": 540},
    {"name": "IJP Road", "lat": 33.6598, "lon": 72.9978, "congestion": "moderate", "speed": 35, "volume": 890},
]

ACCIDENTS = [
    {"location": "Islamabad Expressway", "lat": 33.6248, "lon": 73.0942, "description": "DEMO DATA: Minor collision near Faizabad", "severity": "medium", "status": "active", "reported_at": (datetime.now() - timedelta(minutes=18)).isoformat(timespec="minutes")},
    {"location": "Srinagar Highway", "lat": 33.7080, "lon": 73.0265, "description": "DEMO DATA: Vehicle stalled in the fast lane", "severity": "low", "status": "resolved", "reported_at": (datetime.now() - timedelta(hours=2)).isoformat(timespec="minutes")},
    {"location": "Murree Road", "lat": 33.7025, "lon": 73.1004, "description": "DEMO DATA: Two vehicles involved; lane partially blocked", "severity": "high", "status": "active", "reported_at": (datetime.now() - timedelta(hours=5)).isoformat(timespec="minutes")},
]


def generate_demo_traffic():
    now = datetime.now()
    records = []
    for i, road in enumerate(ROADS):
        records.append({"road_name": road["name"], "lat": road["lat"] + i * 0.0002,
                        "lon": road["lon"], "congestion": road["congestion"],
                        "speed_kph": road["speed"], "volume": road["volume"],
                        "status": "Open" if road["congestion"] != "heavy" else "Heavy Traffic",
                        "recorded_at": (now - timedelta(minutes=i * 5)).isoformat(timespec="minutes")})
    return records


def seed_demo_data_if_empty(db):
    if not db.get_accidents():
        for a in ACCIDENTS:
            db.insert_accident(a["location"], a["lat"], a["lon"], a["description"],
                               a["severity"], a["status"], a["reported_at"])
    if not db.get_traffic_records():
        for r in generate_demo_traffic():
            db.insert_traffic_record(r["road_name"], r["lat"], r["lon"], r["congestion"],
                                     r["speed_kph"], r["volume"], r["status"], r["recorded_at"])
