#!/usr/bin/env python3
"""
Milk Hub ERP - Livestock Event Reminders & Heat Stress Alert Sender
Standalone background worker script designed to run via Windows Task Scheduler or cron.
Safe to execute multiple times a day without duplicate notifications.
"""

import os
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal

# Ensure backend directory is in python path to reuse DB configuration
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
backend_dir = os.path.join(project_root, "backend")
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(backend_dir, ".env"))
load_dotenv(os.path.join(project_root, ".env"))

import mysql.connector

def get_db_connection():
    db_url = os.getenv("DATABASE_URL") or os.getenv("MYSQL_URL")
    if db_url:
        from urllib.parse import urlparse
        parsed = urlparse(db_url)
        return mysql.connector.connect(
            host=parsed.hostname,
            port=parsed.port or 3306,
            user=parsed.username,
            password=parsed.password,
            database=parsed.path.lstrip("/"),
            ssl_disabled=os.getenv("DB_SSL_DISABLED", "False").lower() in ["true", "1"]
        )
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 3306)),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME", "milk_hub")
    )


def notify(author_id, user_id, notif_type, title, body, link=None):
    """
    Inserts an in-app notification row into `notifications`.
    Leaves SMS dispatch as a clearly marked TODO hook.
    """
    if not author_id or not user_id:
        return False
    con = get_db_connection()
    cur = con.cursor()
    try:
        cur.execute("""
            INSERT INTO notifications (author_id, user_id, type, title, body, link, is_read)
            VALUES (%s, %s, %s, %s, %s, %s, 0)
        """, (author_id, user_id, notif_type, title, body, link))
        con.commit()
        # TODO: Hook for external SMS dispatch when SMS integration is enabled for this center
        # e.g., if sms_enabled: send_sms(user_phone, f"{title}: {body}")
        return True
    except Exception as e:
        con.rollback()
        print(f"[NOTIFY ERROR] Failed to record notification: {e}")
        return False
    finally:
        cur.close()
        con.close()


def process_animal_event_reminders():
    """
    Finds PLANNED events due within the next 2 days (and overdue by up to 3 days)
    where notified_at IS NULL, calls notify(...), and sets notified_at = NOW().
    Safe to run twice a day without double-sending.
    """
    print(f"[{datetime.now().isoformat()}] Checking upcoming & overdue animal events...")
    con = get_db_connection()
    cur = con.cursor(dictionary=True)
    sent_count = 0

    try:
        cur.execute("""
            SELECT e.id, e.animal_id, e.user_id, e.author_id, e.event_type, e.due_date, e.notes,
                   a.tag_no, a.name AS animal_name, a.species
            FROM animal_events e
            JOIN animals a ON e.animal_id = a.id
            WHERE e.status = 'PLANNED'
              AND e.notified_at IS NULL
              AND e.due_date >= DATE_SUB(CURDATE(), INTERVAL 3 DAY)
              AND e.due_date <= DATE_ADD(CURDATE(), INTERVAL 2 DAY)
            ORDER BY e.due_date ASC
        """)
        due_events = cur.fetchall()
        print(f"Found {len(due_events)} pending event(s) requiring notifications.")

        for ev in due_events:
            ev_id = ev["id"]
            author_id = ev["author_id"]
            user_id = ev["user_id"]
            ev_type = ev["event_type"].replace("_", " ").title()
            due_str = str(ev["due_date"])
            animal_desc = ev["animal_name"] or f"#{ev['tag_no']}"
            species = ev["species"]
            notes = f" Note: {ev['notes']}" if ev.get("notes") else ""

            today = date.today()
            ev_date = ev["due_date"]
            if hasattr(ev_date, "date"):
                ev_date = ev_date.date()

            if ev_date < today:
                status_txt = f"OVERDUE since {due_str}"
            elif ev_date == today:
                status_txt = "DUE TODAY"
            else:
                status_txt = f"Due on {due_str}"

            title = f"Livestock Reminder: {ev_type} for {animal_desc}"
            body = f"{status_txt}: {ev_type} scheduled for Tag #{ev['tag_no']} ({species}).{notes}"
            link = "/user.html#userAnimalsSection"

            ok = notify(author_id, user_id, "REMINDER", title, body, link)
            if ok:
                cur.execute("UPDATE animal_events SET notified_at = NOW() WHERE id = %s", (ev_id,))
                con.commit()
                sent_count += 1
                print(f"  [SENT] Event #{ev_id} ({ev_type}) notified to Member #{user_id}")
            else:
                print(f"  [FAILED] Could not notify Member #{user_id} for event #{ev_id}")

        print(f"Event reminders finished: {sent_count} sent successfully.")
        return sent_count
    finally:
        cur.close()
        con.close()


def process_heat_stress_alerts():
    """
    Checks centers with latitude & longitude.
    Computes tomorrow's highest THI level.
    If level is moderate, severe, or extreme, sends one notify() per farmer per day.
    Dedupes via heat_alert_log (author_id, alert_date, level) to prevent resending.
    """
    print(f"[{datetime.now().isoformat()}] Checking center heat-stress forecasts...")
    con = get_db_connection()
    cur = con.cursor(dictionary=True)
    alerts_sent = 0

    try:
        cur.execute("""
            SELECT author_id, author_name, milk_center_name, latitude, longitude
            FROM authors
            WHERE latitude IS NOT NULL AND longitude IS NOT NULL
        """)
        centers = cur.fetchall()
        print(f"Found {len(centers)} center(s) with geolocation configured.")

        tomorrow = date.today() + timedelta(days=1)
        tomorrow_str = str(tomorrow)

        for c in centers:
            author_id = c["author_id"]
            center_name = c["milk_center_name"] or c["author_name"]
            lat = float(c["latitude"])
            lng = float(c["longitude"])

            # Check if this center has already been alerted for tomorrow
            cur.execute("""
                SELECT id, level FROM heat_alert_log
                WHERE author_id = %s AND alert_date = %s
            """, (author_id, tomorrow_str))
            if cur.fetchone():
                print(f"  Center {center_name} ({author_id}) already alerted for {tomorrow_str}. Skipping.")
                continue

            # Fetch forecast for tomorrow
            try:
                import requests
                url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lng}&hourly=temperature_2m,relative_humidity_2m&forecast_days=2&timezone=auto"
                resp = requests.get(url, timeout=5)
                if resp.status_code != 200:
                    print(f"  Weather fetch failed for center {author_id}: HTTP {resp.status_code}")
                    continue
                weather_data = resp.json()
            except Exception as e:
                print(f"  Weather fetch error for center {author_id}: {e}")
                continue

            hourly = weather_data.get("hourly") or {}
            times = hourly.get("time") or []
            temps = hourly.get("temperature_2m") or []
            rhs = hourly.get("relative_humidity_2m") or []

            # Analyze hours corresponding to tomorrow
            max_thi = 0.0
            tomorrow_hours = []

            for i in range(min(len(times), len(temps), len(rhs))):
                t_str = times[i]
                if t_str.startswith(tomorrow_str):
                    t = float(temps[i])
                    rh = float(rhs[i])
                    thi = (1.8 * t + 32.0) - (0.55 - 0.0055 * rh) * (1.8 * t - 26.0)
                    if thi > max_thi:
                        max_thi = thi
                    tomorrow_hours.append((t_str, thi))

            if not tomorrow_hours:
                continue

            # Determine level
            if max_thi < 72:
                level = "none"
            elif max_thi < 78:
                level = "mild"
            elif max_thi < 89:
                level = "moderate"
            elif max_thi < 98:
                level = "severe"
            else:
                level = "extreme"

            print(f"  Center {center_name}: Tomorrow's Peak THI = {max_thi:.1f} -> Level: {level.upper()}")

            # Only notify if moderate or higher
            if level in ["moderate", "severe", "extreme"]:
                # Log to heat_alert_log to dedupe future runs
                cur.execute("""
                    INSERT INTO heat_alert_log (author_id, alert_date, level)
                    VALUES (%s, %s, %s)
                """, (author_id, tomorrow_str, level))
                con.commit()

                # Find all registered farmers in this center
                cur.execute("SELECT user_id, user_name FROM users WHERE author_id = %s", (author_id,))
                farmers = cur.fetchall()

                title = f"Heat Stress Alert ({level.upper()}): High Heat Expected Tomorrow"
                body = (
                    f"Warning: Temperature-Humidity Index will reach {level.upper()} levels (peak THI ~{max_thi:.1f}) tomorrow. "
                    f"Provide abundant clean cool water, maximize shed ventilation/fans, and avoid cattle exertion during midday."
                )
                link = "/user.html"

                for f in farmers:
                    notify(author_id, f["user_id"], "HEAT_STRESS", title, body, link)
                    alerts_sent += 1

                print(f"  [HEAT ALERT SENT] Dispatched {len(farmers)} heat stress warnings for center {center_name}.")

        print(f"Heat stress check finished: {alerts_sent} warning notifications sent.")
        return alerts_sent
    finally:
        cur.close()
        con.close()


def main():
    print(f"=== Milk Hub ERP Reminder & Heat Alert Worker ===")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    try:
        reminders = process_animal_event_reminders()
        heat_alerts = process_heat_stress_alerts()
        print(f"Summary: {reminders} event reminder(s) sent, {heat_alerts} heat alert notification(s) sent.")
        print(f"Worker completed successfully at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}.")
    except Exception as e:
        print(f"[FATAL WORKER ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
