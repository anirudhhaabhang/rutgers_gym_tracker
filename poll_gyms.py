import json
import time
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import livepopulartimes

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = BASE_DIR / "rutgers_gym_busyness.json"
TZ = ZoneInfo("America/New_York")
POLL_INTERVAL_SECONDS = 900  # 15 minutes (change to 300 for 5 minutes)

# Regular semester hours: weekday index (0=Mon ... 6=Sun) -> (open_hour, close_hour) or None if closed
# Based on Rutgers Recreation schedule (effective Jan 18, 2027)
RUTGERS_GYMS = [
    {
        "id": "college_ave",
        "name": "College Avenue Gym",
        "query": "(College Avenue Gym) 130 College Ave, New Brunswick, NJ 08901, USA",
        "hours": {
            0: (7, 23), 1: (7, 23), 2: (7, 23), 3: (7, 23),  # Mon-Thu: 7 AM - 11 PM
            4: (7, 21),                                       # Fri: 7 AM - 9 PM
            5: (11, 19),                                      # Sat: 11 AM - 7 PM
            6: (11, 21),                                      # Sun: 11 AM - 9 PM
        },
    },
    {
        "id": "werblin",
        "name": "Sonny Werblin Recreation Center",
        "query": "(Sonny Werblin Recreation Center) 656 Bartholomew Rd, Piscataway, NJ 08854, USA",
        "hours": {
            0: (7, 23), 1: (7, 23), 2: (7, 23), 3: (7, 23),  # Mon-Thu: 7 AM - 11 PM
            4: (7, 21),                                       # Fri: 7 AM - 9 PM
            5: (11, 19),                                      # Sat: 11 AM - 7 PM
            6: (11, 21),                                      # Sun: 11 AM - 9 PM
        },
    },
    {
        "id": "livingston",
        "name": "Livingston Recreation Center",
        "query": "(Livingston Recreation Center) 62 Road 3, Piscataway, NJ 08854, USA",
        "hours": {
            0: (8, 23), 1: (8, 23), 2: (8, 23), 3: (8, 23),  # Mon-Thu: 8 AM - 11 PM
            4: (8, 19),                                       # Fri: 8 AM - 7 PM
            5: (11, 19),                                      # Sat: 11 AM - 7 PM
            6: (11, 21),                                      # Sun: 11 AM - 9 PM
        },
    },
    {
        "id": "cook_douglass",
        "name": "Cook/Douglass Recreation Center",
        "query": "(Cook/Douglass Recreation Center) 50 Biel Rd, New Brunswick, NJ 08901, USA",
        "hours": {
            0: (8, 23), 1: (8, 23), 2: (8, 23), 3: (8, 23),  # Mon-Thu: 8 AM - 11 PM
            4: (8, 19),                                       # Fri: 8 AM - 7 PM
            5: (11, 19),                                      # Sat: 11 AM - 7 PM
            6: (11, 21),                                      # Sun: 11 AM - 9 PM
        },
    },
    {
        "id": "easton_ave",
        "name": "Rutgers Fitness Center @ Easton Ave",
        "query": "(Rutgers Fitness Center) 30 Easton Ave, New Brunswick, NJ 08901, USA",
        "hours": {
            0: (12, 21), 1: (12, 21), 2: (12, 21), 3: (12, 21),  # Mon-Thu: 12 PM - 9 PM
            4: (12, 19),                                          # Fri: 12 PM - 7 PM
            5: None,                                              # Sat: Closed
            6: (15, 21),                                          # Sun: 3 PM - 9 PM
        },
    },
]


def get_gym_hours_today(gym, now: datetime):
    """Return (open_hour, close_hour) for today, or None if closed."""
    today = now.date()
    wd = now.weekday()

    # University winter closure: Dec 24, 2026 - Jan 1, 2027 (all closed)
    if date(2026, 12, 24) <= today <= date(2027, 1, 1):
        return None

    # Jan 2 - Jan 3, 2027: Only Werblin open (11 AM - 7 PM)
    if date(2027, 1, 2) <= today <= date(2027, 1, 3):
        return (11, 19) if gym["id"] == "werblin" else None

    # Jan 4 - Jan 17, 2027: Winter session reduced hours
    if date(2027, 1, 4) <= today <= date(2027, 1, 17):
        if gym["id"] == "werblin":
            return (9, 21) if wd < 5 else (11, 19)
        if gym["id"] == "college_ave":
            return (11, 19) if wd < 5 else None
        return None

    # Regular semester hours
    return gym["hours"].get(wd)


def is_open_now(gym, now: datetime) -> bool:
    window = get_gym_hours_today(gym, now)
    if window is None:
        return False
    open_h, close_h = window
    return open_h <= now.hour < close_h


def load_existing_cache():
    if OUTPUT_FILE.exists():
        try:
            return json.loads(OUTPUT_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {"updated_at": None, "gyms": {}}


def get_typical_score_now(populartimes_list, now: datetime):
    if not populartimes_list:
        return None
    weekday_name = now.strftime("%A")
    for day in populartimes_list:
        if day.get("name") == weekday_name:
            hours = day.get("data", [])
            if 0 <= now.hour < len(hours):
                return hours[now.hour]
    return None


def poll_once():
    now = datetime.now(TZ)
    cache = load_existing_cache()
    gyms_data = cache.get("gyms", {})

    for gym in RUTGERS_GYMS:
        gym_id = gym["id"]
        hours_today = get_gym_hours_today(gym, now)
        open_flag = is_open_now(gym, now)

        existing = gyms_data.get(gym_id, {})
        existing.update({
            "name": gym["name"],
            "is_open": open_flag,
            "hours_today": (
                f"{hours_today[0]:02d}:00-{hours_today[1]:02d}:00"
                if hours_today else "Closed"
            ),
        })

        # Skip scraping when this specific gym is closed
        if not open_flag:
            existing["current_popularity"] = 0
            existing["is_live"] = False
            gyms_data[gym_id] = existing
            print(f"[{now.strftime('%H:%M:%S')}] {gym['name']}: CLOSED — skipped fetch.")
            continue

        try:
            result = livepopulartimes.get_populartimes_by_address(gym["query"])
            current_pop = result.get("current_popularity")
            weekly_profile = result.get("populartimes", [])
            typical_now = get_typical_score_now(weekly_profile, now)

            existing.update({
                "address": result.get("address"),
                "current_popularity": current_pop,
                "typical_popularity_now": typical_now,
                "is_live": current_pop is not None,
                "weekly_populartimes": weekly_profile,
                "last_fetched": now.isoformat(),
            })
            print(
                f"[{now.strftime('%H:%M:%S')}] {gym['name']}: "
                f"OPEN (live={current_pop}, typical={typical_now})"
            )
        except Exception as e:
            print(f"[{now.strftime('%H:%M:%S')}] Error fetching {gym['name']}: {e}")

        gyms_data[gym_id] = existing
        time.sleep(3)

    payload = {
        "updated_at": now.isoformat(),
        "timezone": "America/New_York",
        "gyms": gyms_data,
    }

    temp_file = OUTPUT_FILE.with_suffix(".tmp")
    temp_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    temp_file.replace(OUTPUT_FILE)


def main():
    print("Starting schedule-aware Rutgers Gym busyness poller...")
    while True:
        poll_once()
        time.sleep(POLL_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
