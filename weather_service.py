# weather_service.py
import requests
from tn_sapcchh_data import DISTRICT_COORDS, get_district_threshold

def compute_sapcchh_alert_tier(today_max: float, yesterday_max: float, threshold: float, has_media_hri: bool = False) -> tuple[str, str]:
    """
    Assigns Green/Yellow/Orange/Red risk tiers based on TN SAPCCHH Chapter 7:
    - Severe Heat: >= threshold + 4.5°C (or >= 45°C)
    - Heatwave: >= threshold (40°C Plains, 37°C Coastal, 30°C Hilly)
    """
    severe_cutoff = min(threshold + 4.5, 45.0)

    if today_max >= severe_cutoff and yesterday_max >= severe_cutoff:
        return "Red", "#d90429"
    elif today_max >= severe_cutoff or (today_max >= threshold and yesterday_max >= threshold):
        return "Orange", "#f77f00"
    elif today_max >= threshold or has_media_hri:
        return "Yellow", "#fcbf49"
    else:
        return "Green", "#2b9348"

def fetch_all_tn_districts_weather() -> dict:
    """Batch-fetches yesterday's and today's max temperature for all 38 TN districts via Open-Meteo."""
    districts = list(DISTRICT_COORDS.keys())
    lats = ",".join(str(DISTRICT_COORDS[d][0]) for d in districts)
    lons = ",".join(str(DISTRICT_COORDS[d][1]) for d in districts)

    url = (
        f"https://open-meteo.com?"
        f"latitude={lats}&longitude={lons}"
        f"&daily=temperature_2m_max&past_days=1&forecast_days=1&timezone=Asia%2FKolkata"
    )
    weather_map = {}
    try:
        resp = requests.get(url, timeout=15).json()
        # Open-Meteo returns a list when multiple coordinates are queried
        results = resp if isinstance(resp, list) else [resp]

        for idx, district in enumerate(districts):
            daily_temps = results[idx].get("daily", {}).get("temperature_2m_max", [None, None])
            yesterday_max = daily_temps[0] if len(daily_temps) > 0 and daily_temps[0] is not None else 35.0
            today_max = daily_temps[1] if len(daily_temps) > 1 and daily_temps[1] is not None else yesterday_max

            zone, threshold = get_district_threshold(district)
            tier, hex_color = compute_sapcchh_alert_tier(today_max, yesterday_max, threshold)

            weather_map[district] = {
                "district": district,
                "lat": DISTRICT_COORDS[district][0],
                "lon": DISTRICT_COORDS[district][1],
                "zone": zone,
                "threshold_c": threshold,
                "yesterday_max_c": round(yesterday_max, 1),
                "today_max_c": round(today_max, 1),
                "alert_tier": tier,
                "color": hex_color,
            }
    except Exception:
        # Fallback baseline if API times out
        for district, (lat, lon) in DISTRICT_COORDS.items():
            zone, threshold = get_district_threshold(district)
            weather_map[district] = {
                "district": district, "lat": lat, "lon": lon, "zone": zone,
                "threshold_c": threshold, "yesterday_max_c": None, "today_max_c": None,
                "alert_tier": "Green", "color": "#2b9348"
            }
    return weather_map
