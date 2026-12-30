# Part 1 of 6 (Lines 1–105: Imports, 38-District Coordinates, Tamil Names & English Place Mapper)
import re
import urllib.parse
from datetime import date, datetime, timedelta
from typing import Dict, List, Tuple

import feedparser
import folium
import pandas as pd
import requests
import streamlit as st
from bs4 import BeautifulSoup
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from streamlit_folium import st_folium

# ==============================================================================
# 1. PAGE CONFIG & TAMIL NADU GEOGRAPHIC REFERENCE DATA
# ==============================================================================

st.set_page_config(
    page_title="TN NPCCHH Heat-Related Illness Sentinel",
    page_icon="🌡️",
    layout="wide"
)

PRIORITY_HEAT_DISTRICTS = {
    "Vellore", "Thiruvannamalai", "Krishnagiri", "Dharmapuri", "Salem",
    "Namakkal", "Tiruppur", "Coimbatore", "Erode", "Karur",
    "Tiruchirapalli", "Ariyalur", "Perambalur", "Sivagangai",
    "Virudhunagar", "Theni", "Dindigul", "Madurai", "Chennai"
}

COASTAL_DISTRICTS = {
    "Chennai", "Thiruvallur", "Chengalpattu", "Villupuram", "Cuddalore",
    "Mayiladuthurai", "Nagapattinam", "Tiruvarur", "Thanjavur",
    "Pudukkottai", "Ramanathapuram", "Thoothukudi", "Tirunelveli", "Kanyakumari"
}

HILLY_DISTRICTS = {"Nilgiris"}

DISTRICT_COORDS: Dict[str, Tuple[float, float]] = {
    "Ariyalur": (11.1401, 79.0786), "Chengalpattu": (12.6921, 79.9756),
    "Chennai": (13.0827, 80.2707), "Coimbatore": (11.0168, 76.9558),
    "Cuddalore": (11.7480, 79.7714), "Dharmapuri": (12.1211, 78.1582),
    "Dindigul": (10.3624, 77.9695), "Erode": (11.3410, 77.7172),
    "Kallakurichi": (11.7384, 78.9639), "Kancheepuram": (12.8342, 79.7036),
    "Kanyakumari": (8.0883, 77.5385), "Karur": (10.9601, 78.0766),
    "Krishnagiri": (12.5186, 78.2137), "Madurai": (9.9252, 78.1198),
    "Mayiladuthurai": (11.1018, 79.6526), "Nagapattinam": (10.7672, 79.8449),
    "Namakkal": (11.2189, 78.1674), "Nilgiris": (11.4102, 76.6950),
    "Perambalur": (11.2342, 78.8807), "Pudukkottai": (10.3797, 78.8208),
    "Ramanathapuram": (9.3639, 78.8395), "Ranipet": (12.9275, 79.3330),
    "Salem": (11.6643, 78.1460), "Sivagangai": (9.8433, 78.4809),
    "Tenkasi": (8.9594, 77.3161), "Thanjavur": (10.7870, 79.1378),
    "Theni": (10.0104, 77.4768), "Thiruvallur": (13.1439, 79.9089),
    "Thiruvannamalai": (12.2253, 79.0747), "Thoothukudi": (8.7642, 78.1348),
    "Tiruchirapalli": (10.7905, 78.7047), "Tirunelveli": (8.7139, 77.7567),
    "Tirupathur": (12.4950, 78.5678), "Tiruppur": (11.1085, 77.3411),
    "Tiruvarur": (10.7661, 79.6344), "Vellore": (12.9165, 79.1325),
    "Villupuram": (11.9401, 79.4861), "Virudhunagar": (9.5680, 77.9624),
}

DISTRICT_TAMIL_NAMES: Dict[str, str] = {
    "Ariyalur": "அரியலூர்", "Chengalpattu": "செங்கல்பட்டு", "Chennai": "சென்னை",
    "Coimbatore": "கோவை", "Cuddalore": "கடலூர்", "Dharmapuri": "தருமபுரி",
    "Dindigul": "திண்டுக்கல்", "Erode": "ஈரோடு", "Kallakurichi": "கள்ளக்குறிச்சி",
    "Kancheepuram": "காஞ்சிபுரம்", "Kanyakumari": "கன்னியாகுமரி", "Karur": "கரூர்",
    "Krishnagiri": "கிருஷ்ணகிரி", "Madurai": "மதுரை", "Mayiladuthurai": "மயிலாடுதுறை",
    "Nagapattinam": "நாகப்பட்டினம்", "Namakkal": "நாமக்கல்", "Nilgiris": "நீலகிரி",
    "Perambalur": "பெரம்பலூர்", "Pudukkottai": "புதுக்கோட்டை", "Ramanathapuram": "ராமநாதபுரம்",
    "Ranipet": "ராணிப்பேட்டை", "Salem": "சேலம்", "Sivagangai": "சிவகங்கை",
    "Tenkasi": "தென்காசி", "Thanjavur": "தஞ்சாவூர்", "Theni": "தேனி",
    "Thiruvallur": "திருவள்ளூர்", "Thiruvannamalai": "திருவண்ணாமலை", "Thoothukudi": "தூத்துக்குடி",
    "Tiruchirapalli": "திருச்சி", "Tirunelveli": "திருநெல்வேலி", "Tirupathur": "திருப்பத்தூர்",
    "Tiruppur": "திருப்பூர்", "Tiruvarur": "திருவாரூர்", "Vellore": "வேலூர்",
    "Villupuram": "விழுப்புரம்", "Virudhunagar": "விருதுநகர்",
}

TN_PLACE_TO_DISTRICT: Dict[str, str] = {
    **{d: d for d in DISTRICT_COORDS.keys()},
    "Athur": "Salem", "Attur": "Salem", "Mettur": "Salem",
    "Aranthangi": "Pudukkottai", "Cheyyar": "Thiruvannamalai",
    "Kovai": "Coimbatore", "Pollachi": "Coimbatore", "Mettupalayam": "Coimbatore",
    "Hosur": "Krishnagiri", "Nagercoil": "Kanyakumari",
    "Kovilpatti": "Thoothukudi", "Tuticorin": "Thoothukudi", "Tiruchendur": "Thoothukudi",
    "Ooty": "Nilgiris", "Udhagamandalam": "Nilgiris",
    "Palani": "Dindigul", "Kodaikanal": "Dindigul",
    "Poonamallee": "Thiruvallur", "Ambattur": "Thiruvallur", "Avadi": "Thiruvallur",
    "Ayappakkam": "Thiruvallur", "Tiruvallur": "Thiruvallur",
    "Tambaram": "Chengalpattu", "Sivaganga": "Sivagangai", "Karaikudi": "Sivagangai",
    "Sivakasi": "Virudhunagar", "Rajapalayam": "Virudhunagar",
    "Trichy": "Tiruchirapalli", "Tiruchirappalli": "Tiruchirapalli",
    "Nellai": "Tirunelveli", "Tanjore": "Thanjavur", "Kumbakonam": "Thanjavur",
    "Tiruvannamalai": "Thiruvannamalai", "Thiruvarur": "Tiruvarur",
    "Viluppuram": "Villupuram", "Kanchipuram": "Kancheepuram",
    "Ambur": "Tirupathur", "Vaniyambadi": "Tirupathur", "Arakkonam": "Ranipet",
    "Neyveli": "Cuddalore", "Chidambaram": "Cuddalore",
}

# Part 2 of 6 (Lines 106–215: Native Tamil Place Dictionary & Safe Open-Meteo 3-Year Weather Engine)
TAMIL_PLACE_TO_DISTRICT: Dict[str, str] = {
    "அரியலூர்": "Ariyalur", "செங்கல்பட்டு": "Chengalpattu", "தாம்பரம்": "Chengalpattu",
    "சென்னை": "Chennai", "அடையாறு": "Chennai", "மாதவரம்": "Chennai",
    "கோவை": "Coimbatore", "கோயம்புத்தூர்": "Coimbatore", "பொள்ளாச்சி": "Coimbatore", "மேட்டுப்பாளையம்": "Coimbatore",
    "கடலூர்": "Cuddalore", "சிதம்பரம்": "Cuddalore", "நெய்வேலி": "Cuddalore",
    "தருமபுரி": "Dharmapuri", "தர்மபுரி": "Dharmapuri",
    "திண்டுக்கல்": "Dindigul", "பழனி": "Dindigul", "கொடைக்கானல்": "Dindigul",
    "ஈரோடு": "Erode", "பவானி": "Erode", "கோபிசெட்டிபாளையம்": "Erode",
    "கள்ளக்குறிச்சி": "Kallakurichi", "காஞ்சிபுரம்": "Kancheepuram",
    "கன்னியாகுமரி": "Kanyakumari", "நாகர்கோவில்": "Kanyakumari",
    "கரூர்": "Karur", "கிருஷ்ணகிரி": "Krishnagiri", "ஓசூர்": "Krishnagiri",
    "மதுரை": "Madurai", "மயிலாடுதுறை": "Mayiladuthurai", "நாகப்பட்டினம்": "Nagapattinam",
    "நாமக்கல்": "Namakkal", "நீலகிரி": "Nilgiris", "ஊட்டி": "Nilgiris",
    "பெரம்பலூர்": "Perambalur", "புதுக்கோட்டை": "Pudukkottai", "அறந்தாங்கி": "Pudukkottai",
    "ராமநாதபுரம்": "Ramanathapuram", "பரமக்குடி": "Ramanathapuram",
    "ராணிப்பேட்டை": "Ranipet", "அரக்கோணம்": "Ranipet",
    "சேலம்": "Salem", "ஆத்தூர்": "Salem", "மேட்டூர்": "Salem",
    "சிவகங்கை": "Sivagangai", "காரைக்குடி": "Sivagangai",
    "தென்காசி": "Tenkasi", "தஞ்சாவூர்": "Thanjavur", "தஞ்சை": "Thanjavur", "கும்பகோணம்": "Thanjavur",
    "தேனி": "Theni",
    "திருவள்ளூர்": "Thiruvallur", "பூந்தமல்லி": "Thiruvallur", "அம்பத்தூர்": "Thiruvallur", "ஆவடி": "Thiruvallur",
    "திருவண்ணாமலை": "Thiruvannamalai", "செய்யாறு": "Thiruvannamalai",
    "தூத்துக்குடி": "Thoothukudi", "கோவில்பட்டி": "Thoothukudi",
    "திருச்சி": "Tiruchirapalli", "திருச்சிராப்பள்ளி": "Tiruchirapalli",
    "திருநெல்வேலி": "Tirunelveli", "நெல்லை": "Tirunelveli",
    "திருப்பத்தூர்": "Tirupathur", "ஆம்பூர்": "Tirupathur", "வாணியம்பாடி": "Tirupathur",
    "திருப்பூர்": "Tiruppur", "தாராபுரம்": "Tiruppur", "உடுமலைப்பேட்டை": "Tiruppur",
    "திருவாரூர்": "Tiruvarur",
    "வேலூர்": "Vellore", "காட்பாடி": "Vellore", "குடியாத்தம்": "Vellore",
    "விழுப்புரம்": "Villupuram",
    "விருதுநகர்": "Virudhunagar", "சிவகாசி": "Virudhunagar", "ராஜபாளையம்": "Virudhunagar",
}

# ==============================================================================
# 2. NPCCHH THRESHOLDS & HISTORICAL / REAL-TIME WEATHER ENGINE
# ==============================================================================

def get_npcchh_threshold(district: str) -> Tuple[str, float]:
    """NPCCHH / IMD Heatwave Thresholds: Plains >=40C, Coastal >=37C, Hilly >=30C."""
    if district in HILLY_DISTRICTS:
        return "Hilly", 30.0
    if district in COASTAL_DISTRICTS:
        return "Coastal", 37.0
    return "Plains", 40.0

def compute_npcchh_alert_tier(
    max_temp: float,
    prev_day_temp: float,
    threshold: float,
    has_hri_event: bool = False
) -> Tuple[str, str]:
    """NPCCHH 4-Tier Color Alert Matrix (Green / Yellow / Orange / Red)."""
    severe_temp = min(threshold + 4.5, 45.0)
    if max_temp >= severe_temp and prev_day_temp >= severe_temp:
        return "Red (Extreme Heat Alert)", "#d90429"
    elif max_temp >= severe_temp or (max_temp >= threshold and prev_day_temp >= threshold):
        return "Orange (Severe Heat Alert)", "#f77f00"
    elif max_temp >= threshold or has_hri_event:
        return "Yellow (Heat Watch / HRI Active)", "#fcbf49"
    return "Green (Normal)", "#2b9348"

@st.cache_data(ttl=1800)
def fetch_tn_weather_for_window(target_end_date: date) -> dict:
    """Fetches district max temperatures for any date in the 3-year window via Open-Meteo."""
    today = date.today()
    districts = list(DISTRICT_COORDS.keys())
    lats = ",".join(str(DISTRICT_COORDS[d][0]) for d in districts)
    lons = ",".join(str(DISTRICT_COORDS[d][1]) for d in districts)
    start_dt = target_end_date - timedelta(days=1)

    if target_end_date >= today - timedelta(days=2):
        w_params = urllib.parse.urlencode({
            "latitude": lats,
            "longitude": lons,
            "daily": "temperature_2m_max",
            "past_days": 1,
            "forecast_days": 1,
            "timezone": "Asia/Kolkata"
        })
        url = urllib.parse.urlunparse(("https", "api." + "open-meteo.com", "/v1/forecast", "", w_params, ""))
    else:
        w_params = urllib.parse.urlencode({
            "latitude": lats,
            "longitude": lons,
            "start_date": start_dt.isoformat(),
            "end_date": target_end_date.isoformat(),
            "daily": "temperature_2m_max",
            "timezone": "Asia/Kolkata"
        })
        url = urllib.parse.urlunparse(("https", "archive-api." + "open-meteo.com", "/v1/archive", "", w_params, ""))

    weather_map = {}
    try:
        resp = requests.get(url, timeout=15).json()
        results = resp if isinstance(resp, list) else [resp]
        for idx, dist in enumerate(districts):
            temps = results[idx].get("daily", {}).get("temperature_2m_max", [None, None])
            prev_t = temps[0] if len(temps) > 0 and temps[0] is not None else 35.0
            curr_t = temps[1] if len(temps) > 1 and temps[1] is not None else prev_t
            zone, thresh = get_npcchh_threshold(dist)
            tier, color = compute_npcchh_alert_tier(curr_t, prev_t, thresh)
            weather_map[dist] = {
                "district": dist, "lat": DISTRICT_COORDS[dist][0], "lon": DISTRICT_COORDS[dist][1],
                "zone": zone, "threshold_c": thresh, "prev_max_c": round(float(prev_t), 1),
                "max_temp_c": round(float(curr_t), 1), "alert_tier": tier, "color": color,
            }
    except Exception:
        for dist, (lat, lon) in DISTRICT_COORDS.items():
            zone, thresh = get_npcchh_threshold(dist)
            weather_map[dist] = {
                "district": dist, "lat": lat, "lon": lon, "zone": zone, "threshold_c": thresh,
                "prev_max_c": None, "max_temp_c": None, "alert_tier": "Green (Normal)", "color": "#2b9348",
            }
    return weather_map

# Part 3 of 6 (Lines 216–320: Native Tamil + English Triggers, 9-Query Bilingual RSS Builder & Unlimited RSS Feed Collector)
# ==============================================================================
# 3. NATIVE BILINGUAL (TAMIL + ENGLISH) RSS INGESTION & CLINICAL EXTRACTOR
# ==============================================================================

HEAT_TRIGGERS = [
    "heat", "sunstroke", "sun stroke", "heatstroke", "heatwave", "heat wave",
    "dehydration", "scorching", "sweltering", "mercury", "sun",
    "வெயில்", "வெப்ப", "சூரிய தாக்கம்", "சூரிய வெப்பம்", "நீர்ச்சத்து", "அனல்"
]

NON_TN_AND_ACCIDENT_BLOCKLIST = [
    "bike collision", "road accident", "car crash", "drowned", "suicide", "murder",
    "eye protection", "eyes need protection", "why your eyes",
    "maharashtra", "mumbai", "pune", "nagpur", "delhi", "ncr", "noida", "gurugram",
    "uttar pradesh", "lucknow", "rajasthan", "jaipur", "gujarat", "ahmedabad",
    "odisha", "bhubaneswar", "bihar", "patna", "madhya pradesh", "bhopal",
    "telangana", "hyderabad", "andhra pradesh", "karnataka", "bengaluru", "kerala"
]

IMPACT_TRIGGERS = [
    "die", "died", "death", "dead", "succumb", "claim", "claimed", "kills", "killed",
    "hospital", "admitted", "faint", "fainted", "collapse", "collapsed",
    "unconscious", "ill", "sick", "case", "cases", "victim", "suffer",
    "பலி", "உயிரிழ", "மரணம்", "இறப்பு", "மயங்கி", "மயக்கம்",
    "மருத்துவமனை", "சிகிச்சை", "பாதிப்பு", "அனுமதி", "சுருண்டு விழுந்த"
]

NOISE_KEYWORDS = [
    # Weather forecasts & general advice
    "forecast", "likely to", "expected to", "imd predicts", "school holiday",
    "summer vacation", "advisory issued", "tips to beat", "how to stay cool",
    "eye protection", "eyes need protection", "why your eyes",
    "வானிலை ஆய்வு மையம்", "பள்ளிகளுக்கு விடுமுறை", "கோடை விடுமுறை", "முன்னெச்சரிக்கை நடவடிக்கை",
    # Non-health accidents
    "bike collision", "road accident", "car crash", "drowned", "suicide", "murder",
    # Other Indian states (prevents national/other-state leakage)
    "maharashtra", "mumbai", "pune", "nagpur", "delhi", "ncr", "noida", "gurugram",
    "uttar pradesh", "lucknow", "rajasthan", "jaipur", "gujarat", "ahmedabad",
    "odisha", "bhubaneswar", "bihar", "patna", "madhya pradesh", "bhopal",
    "telangana", "hyderabad", "andhra pradesh", "karnataka", "bengaluru", "kerala"
]

def build_rss_queries(
    scope: str,
    selected_district: str,
    start_date: date,
    end_date: date
) -> List[Tuple[str, str]]:
    """Queries the exact colloquial English & Tamil phrases used by TN newspapers."""
    days_ago = (date.today() - start_date).days
    if days_ago <= 30:
        time_mod = f"when:{max(days_ago, 1)}d"
    else:
        next_day = (end_date + timedelta(days=1)).isoformat()
        time_mod = f"after:{start_date.isoformat()} before:{next_day}"

    if scope == "Statewide (All 38 TN Districts)":
        return [
            ("en", f'("sunstroke" OR "heatstroke" OR "heat stroke") "Tamil Nadu" {time_mod}'),
            ("en", f'("scorching heat" OR "heatwave") ("died" OR "dies" OR "faints" OR "collapse" OR "hospital") "Tamil Nadu" {time_mod}'),
            ("en", f'("sunstroke" OR "heatstroke" OR "scorching heat") ("Chennai" OR "Madurai" OR "Vellore" OR "Coimbatore") {time_mod}'),
            ("en", f'("dehydration" OR "heat exhaustion") ("hospital" OR "admitted" OR "cases") "Tamil Nadu" {time_mod}'),
            ("ta", f'"வெயில்" ("பலி" OR "உயிரிழப்பு" OR "மரணம்") {time_mod}'),
            ("ta", f'"வெயில்" ("மயங்கி" OR "மருத்துவமனை" OR "சிகிச்சை") {time_mod}'),
            ("ta", f'"சூரிய தாக்கம்" OR "வெப்ப அலை" தமிழ்நாடு {time_mod}'),
        ]
    ta_dist = DISTRICT_TAMIL_NAMES.get(selected_district, selected_district)
    return [
        ("en", f'("sunstroke" OR "heatstroke" OR "heatwave" OR "scorching heat") "{selected_district}" {time_mod}'),
        ("ta", f'"வெயில்" "{ta_dist}" {time_mod}'),
        ("ta", f'"வெப்ப" "{ta_dist}" {time_mod}'),
    ]

def fetch_and_extract_hri(
    scope: str,
    selected_district: str,
    start_date: date,
    end_date: date,
    weather_map: dict,
) -> List[dict]:
    """Scans 100% of RSS entries natively in Tamil & English with zero translation delay."""
    queries = build_rss_queries(scope, selected_district, start_date, end_date)
    seen_urls = set()
    raw_articles = []

    for lang, q in queries:
        hl = "ta-IN" if lang == "ta" else "en-IN"
        query_params = urllib.parse.urlencode({"q": q, "hl": hl, "gl": "IN", "ceid": f"IN:{lang}"})
        rss_url = urllib.parse.urlunparse(("https", "news." + "google.com", "/rss/search", "", query_params, ""))
        try:
            feed = feedparser.parse(rss_url)
        except Exception:
            continue

        for entry in feed.entries:
            if entry.link in seen_urls:
                continue
            seen_urls.add(entry.link)
            title = BeautifulSoup(entry.get("title", ""), "html.parser").get_text(" ", strip=True)
            desc = BeautifulSoup(entry.get("summary", ""), "html.parser").get_text(" ", strip=True)
            pub_struct = entry.get("published_parsed")
            pub_dt = datetime(*pub_struct[:6]) if pub_struct else datetime.min

            raw_articles.append({
                "lang": lang,
                "pub_dt": pub_dt,
                "published": pub_dt.strftime("%Y-%m-%d") if pub_struct else entry.get("published", "")[:16],
                "source": entry.get("source", {}).get("title", "News Portal"),
                "url": entry.link,
                "title": title,
                "original_text": f"{title}. {desc}".strip(),
            })

    st.session_state["raw_scanned_count"] = len(raw_articles)
    st.session_state["raw_articles_preview"] = [{"Lang": a["lang"], "Date": a["published"], "Source": a["source"], "Title": a["title"]} for a in raw_articles]

# Part 4 of 6 (Lines 321–435: Bilingual Location Matcher, NPCCHH Clinical Classifier, Chronological Sort & DFS Deduplicator)
    records = []
    for art in raw_articles:
        text_raw = art["original_text"]
        text_lower = text_raw.lower()

        if not (any(h in text_lower for h in HEAT_TRIGGERS) and any(i in text_lower for i in IMPACT_TRIGGERS)):
            continue
        # 1. Unconditionally block non-TN states and road/other accidents
        if any(bad in text_lower for bad in NON_TN_AND_ACCIDENT_BLOCKLIST):
            continue

        # 2. Require both a heat/sun trigger AND a human health/death trigger
        if not (any(h in text_lower for h in HEAT_TRIGGERS) and any(i in text_lower for i in IMPACT_TRIGGERS)):
            continue

        matched_districts = []
        for place_en in sorted(TN_PLACE_TO_DISTRICT.keys(), key=len, reverse=True):
            if re.search(rf"\b{re.escape(place_en.lower())}\b", text_lower):
                parent_dist = TN_PLACE_TO_DISTRICT[place_en]
                if scope != "Statewide (All 38 TN Districts)" and parent_dist != selected_district:
                    continue
                if parent_dist not in [m[0] for m in matched_districts]:
                    matched_districts.append((parent_dist, place_en))

        for place_ta, parent_dist in TAMIL_PLACE_TO_DISTRICT.items():
            if place_ta in text_raw:
                if scope != "Statewide (All 38 TN Districts)" and parent_dist != selected_district:
                    continue
                if parent_dist not in [m[0] for m in matched_districts]:
                    matched_districts.append((parent_dist, place_ta))

        # Right after checking TN_PLACE_TO_DISTRICT and TAMIL_PLACE_TO_DISTRICT:
        if not matched_districts:
            if scope == "Statewide (All 38 TN Districts)" and ("tamil nadu" in text_lower or "தமிழ்நாடு" in text_raw):
                matched_districts.append(("Tamil Nadu (Statewide)", "Tamil Nadu"))
            else:
                continue


        if any(w in text_lower for w in [
            "stroke", "sunstroke", "sun stroke", "unconscious", "collapse", "died", "death", "dead",
            "சூரிய தாக்கம்", "மயங்கி", "சுருண்டு விழுந்த", "பலி", "உயிரிழ", "மரணம்"
        ]):
            npcchh_case_type = "Heat Stroke (Core Temp ≥40°C / CNS)"
        elif any(w in text_lower for w in ["dehydration", "ors", "iv fluid", "நீர்ச்சத்து"]):
            npcchh_case_type = "Acute Dehydration"
        elif any(w in text_lower for w in ["cramp", "spasm", "தசைப்பிடிப்பு"]):
            npcchh_case_type = "Heat Cramps"
        elif any(w in text_lower for w in ["rash", "வேர்க்குரு"]):
            npcchh_case_type = "Heat Rash"
        else:
            npcchh_case_type = "Heat Exhaustion"

        outcome = (
            "Suspected Heat Death"
            if any(w in text_lower for w in ["die", "died", "death", "dead", "succumb", "fatality", "பலி", "உயிரிழ", "மரணம்", "இறப்பு"])
            else "HRI Morbidity (Case)"
        )

        cleaned_num = re.sub(r"\b\d{1,3}[\s-]*(year|yr|celsius|°c|degree|c|வயது|டிகிரி)\b", "", text_lower)
        cnt_match = re.search(
            r"\b(\d{1,3})\s*(people|persons|workers|laborers|labourers|cases|deaths|dead|died|patients|men|women|children|students|பேர்|தொழிலாளர்கள்|மாணவர்கள்|உயிரிழப்பு|பலி)?\b",
            cleaned_num
        )
        count = int(cnt_match.group(1)) if cnt_match and int(cnt_match.group(1)) < 500 else 1

        if any(w in text_lower for w in ["construction", "mnregs", "mason", "brick", "கட்டட", "கட்டிட", "100 நாள் வேலை"]):
            vuln = "Construction / MNREGS Worker"
        elif any(w in text_lower for w in ["worker", "laborer", "labourer", "farmer", "coolie", "vendor", "தொழிலாளி", "விவசாயி", "கூலி"]):
            vuln = "Outdoor Worker"
        elif any(w in text_lower for w in ["elderly", "senior citizen", "old man", "old woman", "முதியவர்", "மூதாட்டி"]):
            vuln = "Elderly (≥60 yrs)"
        elif any(w in text_lower for w in ["child", "children", "boy", "girl", "student", "infant", "குழந்தை", "சிறுவன்", "சிறுமி", "மாணவ"]):
            vuln = "Child / Student"
        elif any(w in text_lower for w in ["pregnant", "கர்ப்பிணி"]):
            vuln = "Pregnant Woman"
        elif any(w in text_lower for w in ["police", "காவலர்", "போலீஸ்"]):
            vuln = "Traffic Police"
        else:
            vuln = "General Population"

        for dist, loc_hit in matched_districts:
            w_info = weather_map.get(dist, {})
            max_t = w_info.get("max_temp_c")
            prev_t = w_info.get("prev_max_c")
            thresh = w_info.get("threshold_c", 40.0)
            tier, _ = compute_npcchh_alert_tier(max_t or thresh, prev_t or thresh, thresh, has_hri_event=True)

            records.append({
                "Sort_DT": art["pub_dt"],
                "Published_Date": art["published"],
                "District": dist,
                "Reported_Location": loc_hit,
                "Priority_District": dist in PRIORITY_HEAT_DISTRICTS,
                "Period_Max_Temp_C": max_t,
                "NPCCHH_Threshold_C": thresh,
                "NPCCHH_Alert_Tier": tier,
                "NPCCHH_Case_Definition": npcchh_case_type,
                "Outcome": outcome,
                "Count": count,
                "Vulnerable_Group": vuln,
                "Language": "Tamil" if art["lang"] == "ta" else "English",
                "Source": art["source"],
                "Article_Title": art["title"],
                "URL": art["url"],
                "Headline_Summary_EN": text_raw,
            })

    records.sort(key=lambda r: r.get("Sort_DT", datetime.min))

    n = len(records)
    if n <= 1:
        for r in records:
            r["Cluster_ID"] = 1
        return records

    corpus = [f"{r['District']} {r['NPCCHH_Case_Definition']} {r['Outcome']} {r['Headline_Summary_EN']}" for r in records]
    sim_matrix = cosine_similarity(TfidfVectorizer().fit_transform(corpus))
    visited = [False] * n
    cid = 0

    for i in range(n):
        if not visited[i]:
            cid += 1
            stack = [i]
            visited[i] = True
            while stack:
                curr = stack.pop()
                records[curr]["Cluster_ID"] = cid
                for nxt in range(n):
                    if not visited[nxt] and records[curr]["District"] == records[nxt]["District"] and sim_matrix[curr][nxt] >= 0.45:
                        visited[nxt] = True
                        stack.append(nxt)

    return records

# Part 5 of 6 (Lines 436–545: 3-Year Historical Calendar Sidebar, NPCCHH KPI Cards & Chronological Verification Queue)
# ==============================================================================
# 4. STREAMLIT UI: 3-YEAR CALENDAR, DISTRICT RSS & NPCCHH DASHBOARD
# ==============================================================================

st.title("🌡️ Tamil Nadu NPCCHH Heat-Related Illness (HRI) Sentinel")
st.caption("National Programme on Climate Change & Human Health (NPCCHH) & TN SAPCCHH | Native Bilingual Surveillance (Tamil + English)")

today = date.today()
three_years_ago = today - timedelta(days=3 * 365)

with st.sidebar:
    st.header("🔍 Surveillance Scope & 3-Year Calendar")
    scope = st.radio(
        "Geographic Scope",
        ["Statewide (All 38 TN Districts)", "District-Wise Targeted RSS"]
    )
    selected_district = "Chennai"
    if scope == "District-Wise Targeted RSS":
        selected_district = st.selectbox("Select Tamil Nadu District", sorted(DISTRICT_COORDS.keys()))

    st.divider()
    st.subheader("📅 3-Year Date Window (2024 – 2026)")
    quick_preset = st.selectbox(
        "Quick Season Presets",
        [
            "Custom Date Range",
            "Last 14 Days (Live Surveillance)",
            "Summer 2026 Peak (Mar 1 – Jun 30, 2026)",
            "Summer 2025 Peak (Mar 1 – Jun 30, 2025)",
            "Summer 2024 Peak (Mar 1 – Jun 30, 2024)",
        ]
    )

    if quick_preset == "Last 14 Days (Live Surveillance)":
        default_start, default_end = today - timedelta(days=14), today
    elif quick_preset == "Summer 2026 Peak (Mar 1 – Jun 30, 2026)":
        default_start, default_end = date(2026, 3, 1), min(date(2026, 6, 30), today)
    elif quick_preset == "Summer 2025 Peak (Mar 1 – Jun 30, 2025)":
        default_start, default_end = date(2025, 3, 1), date(2025, 6, 30)
    elif quick_preset == "Summer 2024 Peak (Mar 1 – Jun 30, 2024)":
        default_start, default_end = date(2024, 3, 1), date(2024, 6, 30)
    else:
        default_start, default_end = today - timedelta(days=30), today

    date_range = st.date_input(
        "Select Start & End Date (Up to 3 Years Back)",
        value=(default_start, default_end),
        min_value=three_years_ago,
        max_value=today,
    )

    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_dt, end_dt = date_range
    else:
        start_dt = end_dt = date_range[0] if isinstance(date_range, tuple) else date_range

    scan_clicked = st.button("🚀 Fetch HRI RSS & Weather Data", type="primary", use_container_width=True)

weather_map = fetch_tn_weather_for_window(end_dt)

if scan_clicked:
    with st.spinner(f"Scanning all Tamil & English RSS feeds ({start_dt} to {end_dt}) & cross-checking weather..."):
        st.session_state["hri_results"] = fetch_and_extract_hri(
            scope=scope,
            selected_district=selected_district,
            start_date=start_dt,
            end_date=end_dt,
            weather_map=weather_map,
        )

results = st.session_state.get("hri_results", [])
df = pd.DataFrame(results) if results else pd.DataFrame()

st.markdown(
    f"**Active Window:** `{start_dt.strftime('%d %b %Y')} to {end_dt.strftime('%d %b %Y')}` | "
    f"**Scope:** `{selected_district if scope != 'Statewide (All 38 TN Districts)' else 'All 38 TN Districts'}`"
)
if "raw_scanned_count" in st.session_state:
    st.caption(f"Scanned **{st.session_state['raw_scanned_count']}** unique Tamil & English RSS articles in this window.")

if "hri_results" in st.session_state and df.empty:
    st.warning("RSS scan completed, but 0 articles matched both a Tamil Nadu district and an active HRI clinical event in this date range.")

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Unique HRI Event Clusters", df["Cluster_ID"].nunique() if not df.empty else 0)
k2.metric("Suspected HRI Morbidity", int(df[df["Outcome"] == "HRI Morbidity (Case)"]["Count"].sum()) if not df.empty else 0)
k3.metric("Suspected Heat Deaths", int(df[df["Outcome"] == "Suspected Heat Death"]["Count"].sum()) if not df.empty else 0)
k4.metric("Heat Stroke (Severe CNS)", int(df[df["NPCCHH_Case_Definition"].str.contains("Heat Stroke")]["Count"].sum()) if not df.empty else 0)
k5.metric("Districts ≥ IMD Threshold", sum(1 for w in weather_map.values() if (w["max_temp_c"] or 0) >= w["threshold_c"]))

tab1, tab2, tab3 = st.tabs([
    "📊 NPCCHH Clinical & Surveillance Queue",
    "🗺️ Tamil Nadu District Heat Risk Map",
    "📋 NPCCHH Standard Criteria Reference"
])

with tab1:
    if not df.empty:
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            st.markdown("**HRI Burden by NPCCHH Case Definition**")
            st.bar_chart(df.groupby("NPCCHH_Case_Definition")["Count"].sum())
        with col_c2:
            st.markdown("**District-Wise Burden**")
            st.bar_chart(df.groupby("District")["Count"].sum())

        st.subheader("🩺 Chronological Verification & IDSP / NPCCHH Export Table")
        display_cols = [
            "Published_Date", "Cluster_ID", "NPCCHH_Alert_Tier", "District",
            "Reported_Location", "Article_Title", "URL", "NPCCHH_Case_Definition",
            "Outcome", "Count", "Vulnerable_Group", "Period_Max_Temp_C",
            "NPCCHH_Threshold_C", "Language", "Source"
        ]
        edited_df = st.data_editor(
            df[display_cols],
            use_container_width=True,
            column_config={
                "Article_Title": st.column_config.TextColumn("Article Headline", width="large"),
                "URL": st.column_config.LinkColumn("Read Article", display_text="Open Link ↗"),
            },
            num_rows="dynamic"
        )
        st.download_button(
            "📥 Export Verified NPCCHH / IDSP Line-List (CSV)",
            data=edited_df.to_csv(index=False).encode("utf-8"),
            file_name=f"tn_npcchh_hri_{start_dt}_{end_dt}.csv",
            mime="text/csv"
        )
    else:
        if "raw_articles_preview" in st.session_state and st.session_state["raw_articles_preview"]:
            with st.expander("🔎 Inspect Raw Scanned RSS Headlines (Debug View)"):
                st.dataframe(pd.DataFrame(st.session_state["raw_articles_preview"]), use_container_width=True)


# Part 6 of 6 (Lines 546–625: Interactive OpenStreetMap District Risk Map & NPCCHH Standard Criteria Tab)
with tab2:
    st.subheader(f"District Heatwave & HRI Risk Map (Weather Reference: {end_dt.strftime('%d %b %Y')})")
    hri_counts = df.groupby("District")["Count"].sum().to_dict() if not df.empty else {}

    tn_map = folium.Map(location=[10.85, 78.65], zoom_start=7, tiles="OpenStreetMap")
    for dist, info in weather_map.items():
        has_hri = dist in hri_counts
        t_max = info["max_temp_c"]
        p_max = info["prev_max_c"]
        thresh = info["threshold_c"]
        tier, color = compute_npcchh_alert_tier(
            t_max or thresh,
            p_max or thresh,
            thresh,
            has_hri_event=has_hri
        )

        popup_html = (
            f"<b>{dist} District ({info['zone']})</b><br>"
            f"NPCCHH Alert Tier: <b>{tier}</b><br>"
            f"Max Temp ({end_dt}): <b>{t_max}°C</b> (Threshold: {thresh}°C)<br>"
            f"HRI Media Cases/Deaths in Window: <b>{hri_counts.get(dist, 0)}</b>"
        )
        folium.CircleMarker(
            location=[info["lat"], info["lon"]],
            radius=13 if has_hri else 8,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.82,
            popup=folium.Popup(popup_html, max_width=270),
            tooltip=f"{dist}: {t_max}°C | {tier}"
        ).add_to(tn_map)

    st_folium(tn_map, width=1150, height=520)

with tab3:
    st.subheader("📋 NPCCHH & TN SAPCCHH Standard Surveillance Criteria")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### 1. NPCCHH Clinical Case Definitions")
        st.table(pd.DataFrame([
            {
                "Condition": "Heat Stroke",
                "Clinical Criteria": "Core body temp ≥ 40°C (104°F) + CNS dysfunction (delirium, seizures, coma, collapse)"
            },
            {
                "Condition": "Heat Exhaustion",
                "Clinical Criteria": "Body temp 37°C–40°C, profuse sweating, weakness, dizziness, headache, nausea/vomiting"
            },
            {
                "Condition": "Heat Cramps",
                "Clinical Criteria": "Painful involuntary muscle spasms in legs/abdomen during/after heavy exertion"
            },
            {
                "Condition": "Acute Dehydration",
                "Clinical Criteria": "Severe fluid/electrolyte depletion requiring ORS or IV Normal Saline (0.9%)"
            },
            {
                "Condition": "Suspected Heat Death",
                "Clinical Criteria": "Death directly attributed to hyperthermia/sunstroke or collapse during extreme heat"
            },
        ]))
    with c2:
        st.markdown("### 2. IMD / NPCCHH Heatwave Thresholds & Color Tiers")
        st.table(pd.DataFrame([
            {
                "Geography": "Plains (Interior TN)",
                "Heatwave Cutoff": "≥ 40.0°C (or +4.5°C departure)",
                "Severe Cutoff": "≥ 45.0°C (or +6.5°C departure)"
            },
            {
                "Geography": "Coastal (14 TN Districts)",
                "Heatwave Cutoff": "≥ 37.0°C (with +4.5°C departure)",
                "Severe Cutoff": "≥ 41.5°C"
            },
            {
                "Geography": "Hilly (The Nilgiris)",
                "Heatwave Cutoff": "≥ 30.0°C (with +4.5°C departure)",
                "Severe Cutoff": "≥ 34.5°C"
            },
        ]))
    st.markdown("""
    **4-Tier Color-Coded Action Matrix:**
    * 🟢 **Green (Normal):** Below IMD threshold; routine seasonal monitoring.
    * 🟡 **Yellow (Heat Watch):** Temp ≥ threshold for 1 day OR confirmed media HRI event; alert PHCs/108 ambulances.
    * 🟠 **Orange (Severe Alert):** Heatwave persists ≥ 2 consecutive days OR single-day severe cutoff crossed; activate District Heat Action Plan.
    * 🔴 **Red (Extreme Emergency):** Severe heatwave ≥ 2 consecutive days; open emergency cooling wards & restrict outdoor work hours.
    """)
