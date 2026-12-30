import re
import urllib.parse
from datetime import date, datetime, timedelta
from typing import Dict, List, Tuple

import feedparser
import pandas as pd
import requests
import streamlit as st
from bs4 import BeautifulSoup
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ==============================================================================
# 1. PAGE SETUP & TAMIL NADU 38-DISTRICT LOCATION DICTIONARIES
# ==============================================================================

st.set_page_config(
    page_title="TN Heat-Related Illness Media Scanner",
    page_icon="📰",
    layout="wide"
)

TN_DISTRICTS = [
    "Ariyalur", "Chengalpattu", "Chennai", "Coimbatore", "Cuddalore",
    "Dharmapuri", "Dindigul", "Erode", "Kallakurichi", "Kancheepuram",
    "Kanyakumari", "Karur", "Krishnagiri", "Madurai", "Mayiladuthurai",
    "Nagapattinam", "Namakkal", "Nilgiris", "Perambalur", "Pudukkottai",
    "Ramanathapuram", "Ranipet", "Salem", "Sivagangai", "Tenkasi",
    "Thanjavur", "Theni", "Thiruvallur", "Thiruvannamalai", "Thoothukudi",
    "Tiruchirapalli", "Tirunelveli", "Tirupathur", "Tiruppur", "Tiruvarur",
    "Vellore", "Villupuram", "Virudhunagar"
]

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
    **{d: d for d in TN_DISTRICTS},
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

TAMIL_PLACE_TO_DISTRICT: Dict[str, str] = {
    "அரியலூர்": "Ariyalur", "செங்கல்பட்டு": "Chengalpattu", "தாம்பரம்": "Chengalpattu",
    "சென்னை": "Chennai", "அடையாறு": "Chennai", "மாதவரம்": "Chennai",
    "கோவை": "Coimbatore", "கோயம்புத்தூர்": "Coimbatore", "பொள்ளாச்சி": "Coimbatore",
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
    "தென்காசி": "Tenkasi", "தஞ்சாவூர்": "Thanjavur", "தஞ்சை": "Thanjavur",
    "தேனி": "Theni", "திருவள்ளூர்": "Thiruvallur", "பூந்தமல்லி": "Thiruvallur",
    "அம்பத்தூர்": "Thiruvallur", "ஆவடி": "Thiruvallur",
    "திருவண்ணாமலை": "Thiruvannamalai", "செய்யாறு": "Thiruvannamalai",
    "தூத்துக்குடி": "Thoothukudi", "கோவில்பட்டி": "Thoothukudi",
    "திருச்சி": "Tiruchirapalli", "திருச்சிராப்பள்ளி": "Tiruchirapalli",
    "திருநெல்வேலி": "Tirunelveli", "நெல்லை": "Tirunelveli",
    "திருப்பத்தூர்": "Tirupathur", "ஆம்பூர்": "Tirupathur", "வாணியம்பாடி": "Tirupathur",
    "திருப்பூர்": "Tiruppur", "தாராபுரம்": "Tiruppur", "உடுமலைப்பேட்டை": "Tiruppur",
    "திருவாரூர்": "Tiruvarur", "வேலூர்": "Vellore", "காட்பாடி": "Vellore",
    "விழுப்புரம்": "Villupuram", "விருதுநகர்": "Virudhunagar", "சிவகாசி": "Virudhunagar",
}


# ==============================================================================
# 2. STRICT HRI-ONLY TRIGGERS & BILINGUAL RSS MEDIA SCANNER
# ==============================================================================

HEAT_TRIGGERS = [
    "heatstroke", "heat stroke", "sunstroke", "sun stroke", "heatwave", "heat wave",
    "heat exhaustion", "heat cramps", "heat rash", "hyperthermia", "dehydration", "dehydrated",
    "scorching heat", "sweltering heat", "extreme heat",
    "வெயில்", "வெப்ப", "சூரிய தாக்கம்", "சூரிய வெப்பம்", "நீர்ச்சத்து", "அனல்"
]

IMPACT_TRIGGERS = [
    "die", "died", "death", "dead", "succumb", "claim", "claimed", "kills", "killed",
    "fatality", "hospital", "hospitalised", "hospitalized", "admitted", "faint", "fainted",
    "collapse", "collapsed", "unconscious", "case", "cases", "victim", "suffer", "suffering",
    "exhaustion", "cramps", "rash", "treatment", "ward", "ambulance", "108", "ors",
    "பலி", "உயிரிழ", "மரணம்", "இறப்பு", "மயங்கி", "மயக்கம்", "சுருண்டு",
    "மருத்துவமனை", "சிகிச்சை", "பாதிப்பு", "அனுமதி", "அவதி", "மயக்கமடைந்த"
]

BLOCKLIST = [
    "bike collision", "road accident", "car crash", "drowned", "suicide", "murder",
    "food poisoning", "contaminated food", "waterborne", "dengue", "cholera", "malaria",
    "eye protection", "eyes need protection", "why your eyes", "commute stress",
    "shah rukh khan", "bollywood", "actor", "cricket", "ipl", "forecast", "school holiday",
    "ncrb", "across india", "across the country", "centre tells states", "21 states",
    "maharashtra", "mumbai", "pune", "nagpur", "delhi", "ncr", "noida", "gurugram",
    "uttar pradesh", "lucknow", "rajasthan", "jaipur", "gujarat", "ahmedabad",
    "odisha", "bhubaneswar", "sundargarh", "bihar", "patna", "madhya pradesh", "bhopal",
    "telangana", "hyderabad", "andhra pradesh", "karnataka", "bengaluru", "kerala",
    "jalgaon", "pachora", "nagpur", "vidarbha", "marathwada",
    "build heatstroke wards", "ac beds set up", "adds beds", "no bus shelters",
]

DIRECT_TN_FEEDS: Dict[str, Tuple[str, str]] = {
    "Daily Thanthi (தினத்தந்தி)": ("ta", urllib.parse.urlunparse(("https", "www." + "dailythanthi.com", "/feed", "", "", ""))),
    "Oneindia Tamil (ஒன்இந்தியா தமிழ்)": ("ta", urllib.parse.urlunparse(("https", "tamil." + "oneindia.com", "/rss/feeds/tamil-news-fb.xml", "", "", ""))),
    "Dinamani (தினமணி)": ("ta", urllib.parse.urlunparse(("https", "www." + "dinamani.com", "/rss/tamil-nadu.xml", "", "", ""))),
    "The Hindu - Tamil Nadu": ("en", urllib.parse.urlunparse(("https", "www." + "thehindu.com", "/news/national/tamil-nadu/feeder/default.rss", "", "", ""))),
    "New Indian Express - TN": ("en", urllib.parse.urlunparse(("https", "www." + "newindianexpress.com", "/states/tamil-nadu/rssfeed/", "", "", ""))),
}

def build_hri_queries(scope: str, selected_district: str, start_date: date, end_date: date) -> List[Tuple[str, str]]:
    days_ago = (date.today() - start_date).days
    time_mod = f"when:{max(days_ago, 1)}d" if days_ago <= 30 else f"after:{start_date.isoformat()} before:{(end_date + timedelta(days=1)).isoformat()}"
    ta_mod = time_mod if days_ago <= 30 else ""

    if scope == "Statewide (All 38 TN Districts)":
        return [
            ("en", f'(heatstroke OR sunstroke OR "heat stroke" OR "sun stroke") "Tamil Nadu" {time_mod}'),
            ("en", f'("heat exhaustion" OR "dehydration" OR "heat cramps") "Tamil Nadu" {time_mod}'),
            ("en", f'("heatwave" OR "scorching heat") (death OR died OR hospital OR faint OR collapse) "Tamil Nadu" {time_mod}'),
            ("en", f'(heatstroke OR sunstroke OR dehydration) (Chennai OR Thiruvallur OR Chengalpattu OR Kancheepuram OR Ranipet OR Vellore OR Tirupathur) {time_mod}'),
            ("en", f'(heatstroke OR sunstroke OR dehydration) (Thiruvannamalai OR Krishnagiri OR Dharmapuri OR Salem OR Namakkal OR Villupuram OR Kallakurichi) {time_mod}'),
            ("en", f'(heatstroke OR sunstroke OR dehydration) (Coimbatore OR Tiruppur OR Erode OR Nilgiris OR Karur OR Tiruchirapalli OR Perambalur OR Ariyalur) {time_mod}'),
            ("en", f'(heatstroke OR sunstroke OR dehydration) (Cuddalore OR Mayiladuthurai OR Nagapattinam OR Tiruvarur OR Thanjavur OR Pudukkottai) {time_mod}'),
            ("en", f'(heatstroke OR sunstroke OR dehydration) (Madurai OR Dindigul OR Theni OR Sivagangai OR Virudhunagar OR Ramanathapuram) {time_mod}'),
            ("en", f'(heatstroke OR sunstroke OR dehydration) (Thoothukudi OR Tirunelveli OR Tenkasi OR Kanyakumari) {time_mod}'),
            ("ta", f"வெயில் பலி தமிழ்நாடு {ta_mod}".strip()),
            ("ta", f"சூரிய தாக்கம் தமிழ்நாடு {ta_mod}".strip()),
            ("ta", f"வெயில் மயக்கம் சென்னை {ta_mod}".strip()),
            ("ta", f"வெப்ப அலை உயிரிழப்பு {ta_mod}".strip()),
            ("ta", f"வெயில் கொடுமை பலி {ta_mod}".strip()),
            ("ta", "site:dinamalar.com வெயில் பலி OR மயக்கம் OR மருத்துவமனை"),
            ("ta", "site:dinakaran.com OR site:hindutamil.in வெயில் பலி OR சூரிய தாக்கம்"),
        ]
    ta_dist = DISTRICT_TAMIL_NAMES.get(selected_district, selected_district)
    return [
        ("en", f'(heatstroke OR sunstroke OR "heat stroke" OR dehydration) "{selected_district}" {time_mod}'),
        ("en", f'("heatwave" OR "scorching heat") (death OR died OR hospital OR faint) "{selected_district}" {time_mod}'),
        ("ta", f"வெயில் {ta_dist} {ta_mod}".strip()),
        ("ta", f"வெப்ப {ta_dist} {ta_mod}".strip()),
        ("ta", f"சூரிய தாக்கம் {ta_dist} {ta_mod}".strip()),
    ]

def scan_hri_media(scope: str, selected_district: str, start_date: date, end_date: date) -> List[dict]:
    queries = build_hri_queries(scope, selected_district, start_date, end_date)
    seen_urls = set()
    raw_articles = []

    for lang, q in queries:
        hl = "ta-IN" if lang == "ta" else "en-IN"
        params = urllib.parse.urlencode({"q": q, "hl": hl, "gl": "IN", "ceid": f"IN:{lang}"})
        rss_url = urllib.parse.urlunparse(("https", "news." + "google.com", "/rss/search", "", params, ""))
        try:
            feed = feedparser.parse(rss_url)
        except Exception:
            continue

        for entry in feed.entries:
            link = entry.get("link", "")
            if not link or link in seen_urls:
                continue
            pub_struct = entry.get("published_parsed")
            pub_dt = datetime(*pub_struct[:6]) if pub_struct else datetime.min
            if pub_struct and not (start_date <= pub_dt.date() <= end_date):
                continue
            seen_urls.add(link)
            title = BeautifulSoup(entry.get("title", ""), "html.parser").get_text(" ", strip=True)
            desc = BeautifulSoup(entry.get("summary", ""), "html.parser").get_text(" ", strip=True)
            raw_articles.append({
                "lang": lang, "pub_dt": pub_dt,
                "published": pub_dt.strftime("%Y-%m-%d") if pub_struct else entry.get("published", "")[:16],
                "source": entry.get("source", {}).get("title", "News Portal"),
                "url": link, "title": title, "text": f"{title}. {desc}".strip(),
            })

    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    for portal_name, (feed_lang, direct_url) in DIRECT_TN_FEEDS.items():
        try:
            resp = requests.get(direct_url, headers=headers, timeout=8)
            if resp.status_code != 200:
                continue
            direct_feed = feedparser.parse(resp.content)
        except Exception:
            continue

        for entry in direct_feed.entries:
            link = entry.get("link", "")
            if not link or link in seen_urls:
                continue
            pub_struct = entry.get("published_parsed") or entry.get("updated_parsed")
            pub_dt = datetime(*pub_struct[:6]) if pub_struct else datetime.now()
            if pub_struct and not (start_date <= pub_dt.date() <= end_date):
                continue
            seen_urls.add(link)
            title = BeautifulSoup(entry.get("title", ""), "html.parser").get_text(" ", strip=True)
            desc = BeautifulSoup(entry.get("summary", ""), "html.parser").get_text(" ", strip=True)
            raw_articles.append({
                "lang": feed_lang, "pub_dt": pub_dt, "published": pub_dt.strftime("%Y-%m-%d"),
                "source": portal_name, "url": link, "title": title, "text": f"{title}. {desc}".strip(),
            })

    st.session_state["raw_scanned"] = len(raw_articles)
    records = []

    for art in raw_articles:
        text_raw = art["text"]
        text_lower = text_raw.lower()

        if any(bad in text_lower for bad in BLOCKLIST):
            continue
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

        if not matched_districts:
            if scope == "Statewide (All 38 TN Districts)" and ("tamil nadu" in text_lower or "தமிழ்நாடு" in text_raw):
                matched_districts.append(("Tamil Nadu (Statewide)", "Tamil Nadu"))
            else:
                continue

        if any(w in text_lower for w in ["stroke", "sunstroke", "sun stroke", "unconscious", "collapse", "died", "death", "dead", "சூரிய தாக்கம்", "மயங்கி", "பலி", "உயிரிழ", "மரணம்"]):
            hri_type = "Heat Stroke"
        elif any(w in text_lower for w in ["dehydration", "ors", "iv fluid", "நீர்ச்சத்து"]):
            hri_type = "Acute Dehydration"
        elif any(w in text_lower for w in ["cramp", "spasm", "தசைப்பிடிப்பு"]):
            hri_type = "Heat Cramps"
        elif any(w in text_lower for w in ["rash", "வேர்க்குரு"]):
            hri_type = "Heat Rash"
        else:
            hri_type = "Heat Exhaustion"

        outcome = "Suspected Heat Death" if any(w in text_lower for w in ["die", "died", "death", "dead", "succumb", "fatality", "பலி", "உயிரிழ", "மரணம்", "இறப்பு"]) else "HRI Case (Morbidity)"

        cleaned_num = re.sub(r"\b\d{1,3}(?:\.\d+)?\s*(?:year|yr|years|celsius|fahrenheit|°\s*[cf]|degree[s]?|c|f|வயது|டிகிரி)\b", "", text_lower)
        cnt_match = re.search(r"\b(\d{1,3})\s*(people|persons|workers|laborers|labourers|cases|deaths|dead|died|patients|men|women|children|students|பேர்|தொழிலாளர்கள்|மாணவர்கள்|உயிரிழப்பு|பலி)\b", cleaned_num)
        count = int(cnt_match.group(1)) if cnt_match and int(cnt_match.group(1)) < 500 else 1

        for dist, loc_hit in matched_districts:
            records.append({
                "Sort_DT": art["pub_dt"],
                "Date": art["published"],
                "District": dist,
                "Location": loc_hit,
                "HRI_Category": hri_type,
                "Outcome": outcome,
                "Count": count,
                "Language": "Tamil" if art["lang"] == "ta" else "English",
                "Source": art["source"],
                "Headline": art["title"],
                "URL": art["url"],
            })

    records.sort(key=lambda r: r["Sort_DT"])

    n = len(records)
    if n <= 1:
        for r in records:
            r["Cluster_ID"] = 1
        return records

    corpus = [f"{r['District']} {r['HRI_Category']} {r['Outcome']} {r['Headline']}" for r in records]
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

# ==============================================================================
# 3. STREAMLIT MEDIA SCANNER UI
# ==============================================================================

st.title("📰 Tamil Nadu Heat-Related Illness (HRI) Media Scanner")
st.caption("Bilingual (Tamil + English) Media Surveillance for Heat-Related Morbidity & Mortality")

today = date.today()
three_years_ago = today - timedelta(days=3 * 365)

with st.sidebar:
    st.header("🔍 Scanner Controls")
    scope = st.radio("Geographic Scope", ["Statewide (All 38 TN Districts)", "District-Wise Targeted Scan"])
    selected_district = st.selectbox("Select District", TN_DISTRICTS) if scope == "District-Wise Targeted Scan" else "Chennai"

    date_range = st.date_input(
        "Date Window (Up to 3 Years Back)",
        value=(today - timedelta(days=30), today),
        min_value=three_years_ago,
        max_value=today,
    )
    start_dt, end_dt = date_range if isinstance(date_range, tuple) and len(date_range) == 2 else (date_range[0], date_range[0])

    if st.button("🚀 Scan HRI Media News", type="primary", use_container_width=True):
        with st.spinner("Scanning Tamil & English news outlets..."):
            st.session_state["hri_news"] = scan_hri_media(scope, selected_district, start_dt, end_dt)

news_list = st.session_state.get("hri_news", [])
df = pd.DataFrame(news_list) if news_list else pd.DataFrame()

if "raw_scanned" in st.session_state:
    st.caption(f"Scanned **{st.session_state['raw_scanned']}** unique Tamil & English articles between `{start_dt}` and `{end_dt}`.")

ta_count = int((df["Language"] == "Tamil").sum()) if not df.empty else 0
en_count = int((df["Language"] == "English").sum()) if not df.empty else 0

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Unique HRI Events", df["Cluster_ID"].nunique() if not df.empty else 0)
c2.metric("HRI Morbidity (Cases)", int(df[df["Outcome"] == "HRI Case (Morbidity)"]["Count"].sum()) if not df.empty else 0)
c3.metric("Suspected Heat Deaths", int(df[df["Outcome"] == "Suspected Heat Death"]["Count"].sum()) if not df.empty else 0)
c4.metric("Heat Stroke Cases", int(df[df["HRI_Category"] == "Heat Stroke"]["Count"].sum()) if not df.empty else 0)
c5.metric("Language Split", f"{ta_count} TA / {en_count} EN")

if not df.empty:
    ch1, ch2, ch3 = st.columns(3)
    with ch1:
        st.markdown("**By HRI Condition**")
        st.bar_chart(df.groupby("HRI_Category")["Count"].sum())
    with ch2:
        st.markdown("**By District**")
        st.bar_chart(df.groupby("District")["Count"].sum().sort_values(ascending=False))
    with ch3:
        st.markdown("**By News Source**")
        st.bar_chart(df["Source"].value_counts())

    cols = ["Date", "Cluster_ID", "District", "Location", "HRI_Category", "Outcome", "Count", "Language", "Source", "Headline", "URL"]
    edited_df = st.data_editor(
        df[cols],
        use_container_width=True,
        column_config={
            "Headline": st.column_config.TextColumn("Article Headline", width="large"),
            "URL": st.column_config.LinkColumn("Article Link", display_text="Open Link ↗"),
        },
        num_rows="dynamic"
    )
    st.download_button(
        "📥 Download HRI Media Report (CSV)",
        data=edited_df.to_csv(index=False).encode("utf-8"),
        file_name=f"tn_hri_media_{start_dt}_{end_dt}.csv",
        mime="text/csv"
    )
else:
    st.info("Choose **Statewide** or **District-Wise** scope and your **Date Window** in the sidebar, then click **Scan HRI Media News**.")
