import sqlite3
from pathlib import Path
from typing import List, Dict, Optional

DB_PATH = Path(__file__).resolve().parent / "smart_traffic.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    try:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS accidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT NOT NULL,
            lat REAL NOT NULL,
            lon REAL NOT NULL,
            description TEXT,
            severity TEXT NOT NULL,
            status TEXT NOT NULL,
            reported_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS traffic_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            road_name TEXT NOT NULL,
            lat REAL NOT NULL,
            lon REAL NOT NULL,
            congestion TEXT NOT NULL,
            speed_kph REAL NOT NULL,
            volume INTEGER NOT NULL,
            status TEXT,
            recorded_at TEXT NOT NULL
        );
        """)
        conn.commit()
    finally:
        conn.close()


def insert_accident(location: str, lat: float, lon: float, description: str,
                    severity: str, status: str, reported_at: str) -> Optional[int]:
    try:
        conn = get_connection()
        cur = conn.execute("""
            INSERT INTO accidents (location, lat, lon, description, severity, status, reported_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (location, lat, lon, description, severity, status, reported_at))
        conn.commit()
        return cur.lastrowid
    except sqlite3.Error:
        return None
    finally:
        if 'conn' in locals():
            conn.close()


def get_accidents(severity: str = "All", status: str = "All") -> List[Dict]:
    try:
        conn = get_connection()
        query = "SELECT * FROM accidents WHERE 1=1"
        params = []
        if severity != "All":
            query += " AND severity = ?"
            params.append(severity)
        if status != "All":
            query += " AND status = ?"
            params.append(status)
        query += " ORDER BY reported_at DESC, id DESC"
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]
    except sqlite3.Error:
        return []
    finally:
        if 'conn' in locals():
            conn.close()


def update_accident_status(accident_id: int, status: str) -> bool:
    try:
        conn = get_connection()
        conn.execute("UPDATE accidents SET status = ? WHERE id = ?", (status, accident_id))
        conn.commit()
        return True
    except sqlite3.Error:
        return False
    finally:
        if 'conn' in locals():
            conn.close()


def insert_traffic_record(road_name: str, lat: float, lon: float, congestion: str,
                          speed_kph: float, volume: int, status: str, recorded_at: str) -> Optional[int]:
    try:
        conn = get_connection()
        cur = conn.execute("""
            INSERT INTO traffic_records
            (road_name, lat, lon, congestion, speed_kph, volume, status, recorded_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (road_name, lat, lon, congestion, speed_kph, volume, status, recorded_at))
        conn.commit()
        return cur.lastrowid
    except sqlite3.Error:
        return None
    finally:
        if 'conn' in locals():
            conn.close()


def get_traffic_records() -> List[Dict]:
    try:
        conn = get_connection()
        rows = conn.execute("SELECT * FROM traffic_records ORDER BY recorded_at DESC, id DESC").fetchall()
        return [dict(r) for r in rows]
    except sqlite3.Error:
        return []
    finally:
        if 'conn' in locals():
            conn.close()
