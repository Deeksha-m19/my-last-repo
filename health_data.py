from concurrent.futures import ThreadPoolExecutor
import random
import urllib.request
import json
import time
from datetime import datetime


LOCATIONS = [

    # Bhadravati taluk
    {"name": "Bhadravati", "state": "Shivamogga", "region": "Bhadravati",
     "lat": 13.8485, "lon": 75.705, "population": 151000,
     "water_source": "Bhadra River & Municipal Supply", "tier": 2},
    {"name": "Holehonnur", "state": "Shivamogga", "region": "Bhadravati",
     "lat": 13.985, "lon": 75.683, "population": 7000,
     "water_source": "Bhadra River & Borewells", "tier": 2},
    {"name": "Anaveri", "state": "Shivamogga", "region": "Bhadravati",
     "lat": 14.045, "lon": 75.65, "population": 5000,
     "water_source": "Canal & Borewells", "tier": 3},
    {"name": "Antharagange", "state": "Shivamogga", "region": "Bhadravati",
     "lat": 13.8, "lon": 75.74, "population": 4000,
     "water_source": "Borewells", "tier": 3},

    # Sagara taluk
    {"name": "Sagara", "state": "Shivamogga", "region": "Sagara",
     "lat": 14.167, "lon": 75.04, "population": 55000,
     "water_source": "Sharavathi River Supply & Wells", "tier": 3},
    {"name": "Anandapura", "state": "Shivamogga", "region": "Sagara",
     "lat": 14.07, "lon": 75.205, "population": 6000,
     "water_source": "Tanks & Borewells", "tier": 3},
    {"name": "Talaguppa", "state": "Shivamogga", "region": "Sagara",
     "lat": 14.213, "lon": 74.908, "population": 5000,
     "water_source": "Open Wells", "tier": 4},
    {"name": "Tumari", "state": "Shivamogga", "region": "Sagara",
     "lat": 14.085, "lon": 74.86, "population": 3000,
     "water_source": "Open Wells & Backwaters", "tier": 2},

    # Thirthahalli taluk
    {"name": "Thirthahalli", "state": "Shivamogga", "region": "Thirthahalli",
     "lat": 13.688, "lon": 75.245, "population": 15000,
     "water_source": "Tunga River", "tier": 2},
    {"name": "Agumbe", "state": "Shivamogga", "region": "Thirthahalli",
     "lat": 13.503, "lon": 75.09, "population": 600,
     "water_source": "Hill Streams & Wells", "tier": 4},
    {"name": "Mandagadde", "state": "Shivamogga", "region": "Thirthahalli",
     "lat": 13.79, "lon": 75.4, "population": 2000,
     "water_source": "Tunga River", "tier": 3},
    {"name": "Konandur", "state": "Shivamogga", "region": "Thirthahalli",
     "lat": 13.75, "lon": 75.33, "population": 4000,
     "water_source": "Open Wells", "tier": 4},
]

for _i, _loc in enumerate(LOCATIONS, start=1):
    _loc["id"] = _i

DISEASES = ["diarrhea", "typhoid", "cholera", "hepatitis_a", "malaria"]

_TIER_BASELINES = {
    1: {"diarrhea": 420, "typhoid": 140, "cholera": 20, "hepatitis_a": 80, "malaria": 90},
    2: {"diarrhea": 230, "typhoid": 70, "cholera": 6, "hepatitis_a": 45, "malaria": 120},
    3: {"diarrhea": 120, "typhoid": 30, "cholera": 1, "hepatitis_a": 20, "malaria": 60},
    4: {"diarrhea": 45, "typhoid": 10, "cholera": 0, "hepatitis_a": 6, "malaria": 25},
}

_TIER_WATER_QUALITY = {
    1: {"ph": 6.3, "turbidity": 8.2, "chlorine": 0.15, "bacteria_count": 520},
    2: {"ph": 6.9, "turbidity": 5.5, "chlorine": 0.35, "bacteria_count": 260},
    3: {"ph": 7.2, "turbidity": 3.2, "chlorine": 0.55, "bacteria_count": 110},
    4: {"ph": 7.5, "turbidity": 1.6, "chlorine": 0.75, "bacteria_count": 40},
}

_TIER_MORTALITY = {1: 3.6, 2: 2.0, 3: 1.0, 4: 0.5}

_RISK_LABELS = {1: "Critical", 2: "High", 3: "Medium", 4: "Low"}

PRIORITY_WEATHER_CITIES = {"Bhadravati", "Sagara", "Thirthahalli", "Holehonnur", "Agumbe"}

_weather_cache = {}
_WEATHER_CACHE_SECONDS = 15 * 60


def get_live_weather(lat, lon, cache_key):
    now = time.time()
    cached = _weather_cache.get(cache_key)
    if cached and (now - cached["fetched_at"]) < _WEATHER_CACHE_SECONDS:
        return cached["data"]

    fallback = {"temperature_c": None, "rainfall_mm": 0.0, "source": "estimated"}

    try:
        url = (
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}&longitude={lon}"
            "&current=temperature_2m,precipitation"
            "&timezone=auto"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "SmartHealthSystem/1.0"})
        with urllib.request.urlopen(req, timeout=3) as response:
            payload = json.loads(response.read().decode("utf-8"))
        current = payload.get("current", {})
        data = {
            "temperature_c": current.get("temperature_2m"),
            "rainfall_mm": current.get("precipitation", 0.0) or 0.0,
            "source": "live",
        }
        _weather_cache[cache_key] = {"fetched_at": now, "data": data}
        return data
    except Exception:
        if cached:
            return cached["data"]
        _weather_cache[cache_key] = {"fetched_at": now, "data": fallback}
        return fallback


def _time_seed(location_id):
    hour_bucket = datetime.now().strftime("%Y-%m-%d-%H")
    return f"{location_id}-{hour_bucket}"


def _live_cases_for(location):
    rng = random.Random(_time_seed(location["id"]))
    baseline = _TIER_BASELINES[location["tier"]]
    cases = {}
    for disease, base_value in baseline.items():
        variation = rng.uniform(-0.18, 0.18)
        cases[disease] = max(0, round(base_value * (1 + variation)))
    return cases


def _live_water_quality_for(location, rainfall_mm):
    rng = random.Random(_time_seed(location["id"]) + "-water")
    base = _TIER_WATER_QUALITY[location["tier"]]
    rainfall_factor = min(1.5, 1 + (rainfall_mm or 0) / 40)

    return {
        "ph": round(base["ph"] + rng.uniform(-0.2, 0.2), 1),
        "turbidity": round(base["turbidity"] * rainfall_factor + rng.uniform(-0.3, 0.3), 1),
        "chlorine": round(max(0.05, base["chlorine"] - (rainfall_factor - 1) * 0.2), 2),
        "bacteria_count": round(base["bacteria_count"] * rainfall_factor),
    }


def _recompute_risk(total_cases, water_quality):
    score = (total_cases / 80) + (water_quality["turbidity"] / 2) + (water_quality["bacteria_count"] / 200)
    if score >= 9:
        return "Critical"
    elif score >= 6:
        return "High"
    elif score >= 3:
        return "Medium"
    return "Low"


def get_live_snapshot(location):
    weather = None
    if location["name"] in PRIORITY_WEATHER_CITIES:
        weather = get_live_weather(location["lat"], location["lon"], location["name"])

    rainfall_mm = weather["rainfall_mm"] if weather else random.Random(_time_seed(location["id"]) + "-rain").uniform(0, 12)

    cases = _live_cases_for(location)
    total_cases = sum(cases.values())
    water_quality = _live_water_quality_for(location, rainfall_mm)
    risk_level = _recompute_risk(total_cases, water_quality)
    baseline_mortality = _TIER_MORTALITY[location["tier"]]

    return {
        "id": location["id"],
        "name": location["name"],
        "state": location["state"],
        "region": location["region"],
        "latitude": location["lat"],
        "longitude": location["lon"],
        "population": location["population"],
        "water_source": location["water_source"],
        "recent_cases": cases,
        "total_cases": total_cases,
        "risk_level": risk_level,
        "water_quality": water_quality,
        "mortality_rate": baseline_mortality,
        "rainfall_mm": round(rainfall_mm, 1),
        "weather_source": "live" if (weather and weather.get("source") == "live") else "estimated",
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def get_all_locations_live():
    with ThreadPoolExecutor(max_workers=6) as executor:
        return list(executor.map(get_live_snapshot, LOCATIONS))


def get_location_by_id(location_id):
    for loc in LOCATIONS:
        if loc["id"] == location_id:
            return get_live_snapshot(loc)
    return None


def get_locations_grouped_by_region():
    grouped = {}
    for loc in LOCATIONS:
        grouped.setdefault(loc["region"], []).append(loc)
    for region in grouped:
        grouped[region].sort(key=lambda l: l["name"])
    return grouped


def get_hotspot_points():
    points = []
    for snapshot in get_all_locations_live():
        intensity = min(1.0, snapshot["total_cases"] / 600)
        points.append({
            "lat": snapshot["latitude"],
            "lng": snapshot["longitude"],
            "intensity": intensity,
            "cases": snapshot["total_cases"],
            "name": snapshot["name"],
            "risk": snapshot["risk_level"],
        })
    return points


def get_region_summary():
    summary = {}
    for snapshot in get_all_locations_live():
        region = snapshot["region"]
        bucket = summary.setdefault(region, {
            "total_cases": 0, "villages": 0,
            "critical_count": 0, "high_count": 0,
            "medium_count": 0, "low_count": 0,
        })
        bucket["total_cases"] += snapshot["total_cases"]
        bucket["villages"] += 1
        bucket[f"{snapshot['risk_level'].lower()}_count"] += 1
    return summary


def get_disease_distribution():
    totals = {d: 0 for d in DISEASES}
    for snapshot in get_all_locations_live():
        for disease, count in snapshot["recent_cases"].items():
            totals[disease] += count
    return totals


if __name__ == "__main__":
    print(f"Total locations loaded: {len(LOCATIONS)}")
    states = sorted(set(l["state"] for l in LOCATIONS))
    print(f"Districts covered: {len(states)}")
    for s in states:
        print(f"  - {s}")
    print("\nSample live snapshot (Holehonnur):")
    sample = get_location_by_id(2)
    print(json.dumps(sample, indent=2))
