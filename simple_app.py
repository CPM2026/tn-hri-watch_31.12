import re
import urllib.parse
from datetime import date, timedelta
from typing import Dict, List, Tuple

import feedparser
import folium
import pandas as pd
import requests
import streamlit as st
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator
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

# Maps Districts, HUDs, Towns & Aliases -> Parent District (No DDHS names)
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
    """
    Fetches district max temperatures for any date in the 3-year window.
    Uses Open-Meteo Forecast API for recent dates and Archive API for historical dates.
    """
    today = date.today()
    districts = list(DISTRICT_COORDS.keys())
    lats = ",".join(str(DISTRICT_COORDS[d][0]) for d in districts)
    lons = ",".join(str(DISTRICT_COORDS[d][1]) for d in districts)
    start_dt = target_end_date - timedelta(days=1)

    if target_end_date >= today - timedelta(days=2):
        weather_params = urllib.parse.urlencode({
            "latitude": lats,
            "longitude": lons,
            "daily": "temperature_2m_max",
            "past_days": 1,
            "forecast_days": 1,
            "timezone": "Asia/Kolkata"
        })
        url = urllib.parse.urlunparse(("https", "api." + "open-meteo.com", "/v1/forecast", "", weather_params, ""))
    else:
        weather_params = urllib.parse.urlencode({
            "latitude": lats,
            "longitude": lons,
            "start_date": start_dt.isoformat(),
            "end_date": target_end_date.isoformat(),
            "daily": "temperature_2m_max",
            "timezone": "Asia/Kolkata"
        })
        url = urllib.parse.urlunparse(("https", "archive-api." + "open-meteo.com", "/v1/archive", "", weather_params, ""))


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
                "district": dist,
                "lat": DISTRICT_COORDS[dist][0],
                "lon": DISTRICT_COORDS[dist][1],
                "zone": zone,
                "threshold_c": thresh,
                "prev_max_c": round(float(prev_t), 1),
                "max_temp_c": round(float(curr_t), 1),
                "alert_tier": tier,
                "color": color,
            }
    except Exception:
        for dist, (lat, lon) in DISTRICT_COORDS.items():
            zone, thresh = get_npcchh_threshold(dist)
            weather_map[dist] = {
                "district": dist,
                "lat": lat,
                "lon": lon,
                "zone": zone,
                "threshold_c": thresh,
                "prev_max_c": None,
                "max_temp_c": None,
                "alert_tier": "Green (Normal)",
                "color": "#2b9348",
            }
    return weather_map

# ==============================================================================
# 3. STATE & DISTRICT-WISE RSS INGESTION + NPCCHH CLINICAL EXTRACTOR
# ==============================================================================

NOISE_KEYWORDS = [
    "forecast", "likely to", "expected to", "imd predicts", "school holiday",
    "summer vacation", "advisory issued", "tips to beat", "how to stay cool",
    "drink plenty of water", "weather update"
]
HEAT_TRIGGERS = [
    "heat", "sunstroke", "sun stroke", "heatstroke",
    "heatwave", "heat wave", "dehydration", "scorching"
]
# Update IMPACT_TRIGGERS to include common Indian media phrasing:
IMPACT_TRIGGERS = [
    "die", "died", "death", "dead", "succumb", "claim", "claimed", "kills", "killed",
    "hospital", "admitted", "faint", "collapse", "collapsed", "unconscious",
    "ill", "sick", "case", "cases", "victim", "suffer", "heatstroke", "sunstroke"
]

# Add right below IMPACT_TRIGGERS in Part 2 of app.py:
DIRECT_TAMIL_FEEDS = {
    "Daily Thanthi (தினத்தந்தி)": ("ta", urllib.parse.urlunparse(("https", "www." + "dailythanthi.com", "/feed", "", "", ""))),
    "Oneindia Tamil (ஒன்இந்தியா)": ("ta", urllib.parse.urlunparse(("https", "tamil." + "oneindia.com", "/rss/feeds/tamil-news-fb.xml", "", "", ""))),
    "The Hindu - Tamil Nadu": ("en", urllib.parse.urlunparse(("https", "www." + "thehindu.com", "/news/national/tamil-nadu/feeder/default.rss", "", "", ""))),
}

# Add inside build_rss_queries() to also target Dinamalar, Dinakaran & Hindu Tamil Thisai directly:
REGIONAL_SITES_FILTER = "(site:dinamalar.com OR site:dinakaran.com OR site:hindutamil.in OR site:dailythanthi.com OR site:dinamani.com)"

from datetime import date, datetime, timedelta  # Make sure datetime is imported at line 3

def build_rss_queries(
    scope: str,
    selected_district: str,
    start_date: date,
    end_date: date
) -> List[Tuple[str, str]]:
    """Builds Statewide queries covering major TN regional hubs + District-wise queries."""
    days_ago = (date.today() - start_date).days
    if days_ago <= 30:
        time_mod = f"when:{max(days_ago, 1)}d"
    else:
        next_day = (end_date + timedelta(days=1)).isoformat()
        time_mod = f"after:{start_date.isoformat()} before:{next_day}"

    if scope == "Statewide (All 38 TN Districts)":
        return [
            ("en", f'sunstroke ("Tamil Nadu" OR Chennai OR Madurai OR Vellore OR Coimbatore OR Trichy) {time_mod}'),
            ("en", f'heatstroke ("Tamil Nadu" OR Chennai OR Salem OR Erode OR Tirunelveli OR Thanjavur) {time_mod}'),
            ("en", f'heatwave death ("Tamil Nadu" OR Chennai OR Madurai OR Vellore) {time_mod}'),
            ("en", f'dehydration hospital ("Tamil Nadu" OR Chennai OR Coimbatore) {time_mod}'),
            ("ta", f'சூரிய தாக்கம் தமிழ்நாடு {time_mod}'),
            ("ta", f'வெப்ப அலை பலி தமிழ்நாடு {time_mod}'),
            ("ta", f'வெயில் தாக்கம் மருத்துவமனை தமிழ்நாடு {time_mod}'),
        ]
    ta_dist = DISTRICT_TAMIL_NAMES.get(selected_district, selected_district)
    return [
        ("en", f'heatstroke "{selected_district}" {time_mod}'),
        ("en", f'sunstroke "{selected_district}" {time_mod}'),
        ("en", f'heatwave "{selected_district}" {time_mod}'),
        ("ta", f'வெயில் தாக்கம் "{ta_dist}" {time_mod}'),
        ("ta", f'சூரிய தாக்கம் "{ta_dist}" {time_mod}'),
    ]

def fetch_and_extract_hri(
    scope: str,
    selected_district: str,
    start_date: date,
    end_date: date,
    weather_map: dict,
    max_per_query: int = 10
) -> List[dict]:
    """Fetches RSS feeds, translates Tamil -> English, classifies via NPCCHH criteria & deduplicates."""
    queries = build_rss_queries(scope, selected_district, start_date, end_date)
    seen_urls = set()
    raw_articles = []

    for lang, q in queries:
        encoded_q = urllib.parse.quote(q)
        hl = "ta-IN" if lang == "ta" else "en-IN"
    # 1. Safe Google News RSS URL builder (immune to URL copy-paste truncation)
    for lang, q in queries:
        hl = "ta-IN" if lang == "ta" else "en-IN"
        query_params = urllib.parse.urlencode({
            "q": q,
            "hl": hl,
            "gl": "IN",
            "ceid": f"IN:{lang}"
        })
        rss_url = urllib.parse.urlunparse((
            "https",
            "news." + "google.com",
            "/rss/search",
            "",
            query_params,
            ""
        ))
        try:
            feed = feedparser.parse(rss_url)
        except Exception:
            continue
        feed = feedparser.parse(rss_url)

        for entry in feed.entries[:max_per_query]:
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

    records = []
    for art in raw_articles:
        try:
            eng_text = (
                GoogleTranslator(source="ta", target="en").translate(art["original_text"][:4500])
                if art["lang"] == "ta"
                else art["original_text"]
            )
        except Exception:
            eng_text = art["original_text"]

        text_lower = eng_text.lower()
        if not (any(h in text_lower for h in HEAT_TRIGGERS) and any(i in text_lower for i in IMPACT_TRIGGERS)):
            continue
        if any(n in text_lower for n in NOISE_KEYWORDS) and not any(
            w in text_lower for w in ["died", "death", "dead", "admitted", "hospitalized", "collapsed"]
        ):
            continue

        # Strict district matching for BOTH Statewide and District-Wise modes
        matched_districts = []
        for place in sorted(TN_PLACE_TO_DISTRICT.keys(), key=len, reverse=True):
            if re.search(rf"\b{re.escape(place.lower())}\b", text_lower):
                parent_dist = TN_PLACE_TO_DISTRICT[place]
                if scope != "Statewide (All 38 TN Districts)" and parent_dist != selected_district:
                    continue
                if parent_dist not in [m[0] for m in matched_districts]:
                    matched_districts.append((parent_dist, place))

        if not matched_districts:
            continue

        if any(w in text_lower for w in ["stroke", "sunstroke", "sun stroke", "unconscious", "collapse", "died", "death", "dead"]):
            npcchh_case_type = "Heat Stroke (Core Temp ≥40°C / CNS)"
        elif "dehydration" in text_lower or "ors" in text_lower or "iv fluid" in text_lower:
            npcchh_case_type = "Acute Dehydration"
        elif "cramp" in text_lower or "spasm" in text_lower:
            npcchh_case_type = "Heat Cramps"
        elif "rash" in text_lower:
            npcchh_case_type = "Heat Rash"
        else:
            npcchh_case_type = "Heat Exhaustion"

        outcome = (
            "Suspected Heat Death"
            if any(w in text_lower for w in ["die", "died", "death", "dead", "succumb", "fatality"])
            else "HRI Morbidity (Case)"
        )

        cleaned_num = re.sub(r"\b\d{1,3}[\s-]*(year|yr|celsius|°c|degree|c)\b", "", text_lower)
        cnt_match = re.search(
            r"\b(\d{1,4})\s*(people|persons|workers|laborers|labourers|cases|deaths|dead|died|patients|men|women|children|students)?\b",
            cleaned_num
        )
        count = int(cnt_match.group(1)) if cnt_match and int(cnt_match.group(1)) < 500 else 1

        if any(w in text_lower for w in ["construction", "mnregs", "mason", "brick"]):
            vuln = "Construction / MNREGS Worker"
        elif any(w in text_lower for w in ["worker", "laborer", "labourer", "farmer", "coolie", "vendor"]):
            vuln = "Outdoor Worker"
        elif any(w in text_lower for w in ["elderly", "senior citizen", "old man", "old woman", "60-year", "65-year", "70-year"]):
            vuln = "Elderly (≥60 yrs)"
        elif any(w in text_lower for w in ["child", "children", "boy", "girl", "student", "infant"]):
            vuln = "Child / Student"
        elif "pregnant" in text_lower:
            vuln = "Pregnant Woman"
        elif "police" in text_lower:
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
                "Sort_DT": art.get("pub_dt", datetime.min),
                "Published_Date": art.get("published", ""),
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
                "Language": "Tamil" if art.get("lang") == "ta" else "English",
                "Source": art.get("source", "News Portal"),
                "Article_Title": art.get("title", eng_text[:100]),
                "URL": art.get("url", ""),
                "Headline_Summary_EN": eng_text,
            })

    # Sort chronologically (Oldest -> Newest)
    records.sort(key=lambda r: r.get("Sort_DT", datetime.min))
    
    n = len(records)
    if n <= 1:
        for r in records:
            r["Cluster_ID"] = 1
        return records

    corpus = [f"{r['District']} {r['NPCCHH_Case_Definition']} {r['Outcome']} {r['Headline_Summary_EN']}" for r in records]
    sim_matrix = cosine_similarity(TfidfVectorizer(stop_words="english").fit_transform(corpus))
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

    # Fetch Direct Regional Newspaper XML Feeds (for live/recent 7-day windows)
    if end_date >= date.today() - timedelta(days=7):
        for outlet_name, (feed_lang, direct_url) in DIRECT_TAMIL_FEEDS.items():
            feed = feedparser.parse(direct_url)
            try:
                feed = feedparser.parse(rss_url)
            except Exception:
                continue
            for entry in feed.entries[:25]:
                if entry.link in seen_urls:
                    continue
                seen_urls.add(entry.link)
                title = BeautifulSoup(entry.get("title", ""), "html.parser").get_text(" ", strip=True)
                desc = BeautifulSoup(entry.get("summary", ""), "html.parser").get_text(" ", strip=True)
                raw_articles.append({
                    "lang": feed_lang,
                    "published": entry.get("published", ""),
                    "source": outlet_name,
                    "url": entry.link,
                    "original_text": f"{title}. {desc}".strip(),
                })


# ==============================================================================
# 4. STREAMLIT UI: 3-YEAR CALENDAR, DISTRICT RSS & NPCCHH DASHBOARD
# ==============================================================================

st.title("🌡️ Tamil Nadu NPCCHH Heat-Related Illness (HRI) Sentinel")
st.caption("National Programme on Climate Change & Human Health (NPCCHH) & TN SAPCCHH | State & District Bilingual RSS Surveillance")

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
    with st.spinner(f"Scanning Tamil & English RSS feeds ({start_dt} to {end_dt}) & cross-checking weather..."):
        st.session_state["hri_results"] = fetch_and_extract_hri(
            scope=scope,
            selected_district=selected_district,
            start_date=start_dt,
            end_date=end_dt,
            weather_map=weather_map,
        )

results = st.session_state.get("hri_results", [])
df = pd.DataFrame(results) if results else pd.DataFrame()

if "hri_results" in st.session_state and df.empty:
    st.warning("RSS scan completed, but 0 articles matched both a Tamil Nadu district and an active HRI clinical event in this date range. Try expanding the date range or testing Summer 2024 / 2025.")


st.markdown(
    f"**Active Window:** `{start_dt.strftime('%d %b %Y')} to {end_dt.strftime('%d %b %Y')}` | "
    f"**Scope:** `{selected_district if scope != 'Statewide (All 38 TN Districts)' else 'All 38 TN Districts'}`"
)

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

        st.subheader("🩺 Human-in-the-Loop Verification & IDSP / NPCCHH Export Table")
        display_cols = [
            "Published_Date", "Cluster_ID", "NPCCHH_Alert_Tier", "District",
            "Article_Title", "URL", "NPCCHH_Case_Definition", "Outcome",
            "Count", "Vulnerable_Group", "Period_Max_Temp_C", "NPCCHH_Threshold_C",
            "Language", "Source"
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
        st.info("Select your **Statewide** or **District-Wise** scope and **3-Year Date Range** in the sidebar, then click **Fetch HRI RSS & Weather Data**.")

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
