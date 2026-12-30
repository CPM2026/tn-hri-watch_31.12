import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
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
# 1. PAGE CONFIG & CHENNAI NEIGHBORHOOD / HOSPITAL DICTIONARIES
# ==============================================================================

st.set_page_config(
    page_title="Chennai HRI Media Scanner",
    page_icon="🌡️",
    layout="wide"
)

CHENNAI_LOCALITIES_EN: Dict[str, str] = {
    "chennai": "Chennai (General)",
    "madras": "Chennai (General)",
    "adyar": "Adyar (South Chennai)",
    "anna nagar": "Anna Nagar (Central Chennai)",
    "t nagar": "T. Nagar (Central Chennai)",
    "thyagaraya nagar": "T. Nagar (Central Chennai)",
    "tambaram": "Tambaram (South Suburb)",
    "ambattur": "Ambattur (West Chennai)",
    "avadi": "Avadi (West Suburb)",
    "ayappakkam": "Ayappakkam (West Chennai)",
    "guindy": "Guindy (South Chennai)",
    "velachery": "Velachery (South Chennai)",
    "royapuram": "Royapuram (North Chennai)",
    "tondiarpet": "Tondiarpet (North Chennai)",
    "thiruvottiyur": "Thiruvottiyur (North Chennai)",
    "perambur": "Perambur (North Chennai)",
    "madhavaram": "Madhavaram (North Chennai)",
    "manali": "Manali (North Chennai)",
    "mylapore": "Mylapore (Central Chennai)",
    "triplicane": "Triplicane (Central Chennai)",
    "egmore": "Egmore (Central Chennai)",
    "kilpauk": "Kilpauk / KMC Hospital (Central)",
    "kodambakkam": "Kodambakkam (Central Chennai)",
    "vadapalani": "Vadapalani (Central Chennai)",
    "porur": "Porur (West Chennai)",
    "poonamallee": "Poonamallee (West Suburb)",
    "valasaravakkam": "Valasaravakkam (West Chennai)",
    "alandur": "Alandur (South Chennai)",
    "sholinganallur": "Sholinganallur (OMR / South)",
    "omr": "OMR Corridor (South Chennai)",
    "ecr": "ECR Corridor (South Chennai)",
    "chromepet": "Chromepet / GH (South Suburb)",
    "pallavaram": "Pallavaram (South Suburb)",
    "medavakkam": "Medavakkam (South Suburb)",
    "perungudi": "Perungudi (South Chennai)",
    "thiruvanmiyur": "Thiruvanmiyur (South Chennai)",
    "marina": "Marina / Triplicane (Central)",
    "stanley": "Royapuram / Stanley GH (North)",
    "rajiv gandhi": "Park Town / RGGGH (Central)",
    "omandurar": "Triplicane / Omandurar GH (Central)",
    "royapettah": "Royapettah / GH (Central)",
}

CHENNAI_LOCALITIES_TA: Dict[str, str] = {
    "சென்னை": "Chennai (General)",
    "அடையாறு": "Adyar (South Chennai)",
    "அண்ணா நகர்": "Anna Nagar (Central Chennai)",
    "தி.நகர்": "T. Nagar (Central Chennai)",
    "தாம்பரம்": "Tambaram (South Suburb)",
    "அம்பத்தூர்": "Ambattur (West Chennai)",
    "ஆவடி": "Avadi (West Suburb)",
    "அயப்பாக்கம்": "Ayappakkam (West Chennai)",
    "கிண்டி": "Guindy (South Chennai)",
    "வேளச்சேரி": "Velachery (South Chennai)",
    "ராயபுரம்": "Royapuram (North Chennai)",
    "தண்டையார்பேட்டை": "Tondiarpet (North Chennai)",
    "திருவொற்றியூர்": "Thiruvottiyur (North Chennai)",
    "பெரம்பூர்": "Perambur (North Chennai)",
    "மாதவரம்": "Madhavaram (North Chennai)",
    "மணலி": "Manali (North Chennai)",
    "மயிலாப்பூர்": "Mylapore (Central Chennai)",
    "திருவல்லிக்கேணி": "Triplicane (Central Chennai)",
    "எழும்பூர்": "Egmore (Central Chennai)",
    "கீழ்ப்பாக்கம்": "Kilpauk / KMC Hospital (Central)",
    "கோடம்பாக்கம்": "Kodambakkam (Central Chennai)",
    "வடபழனி": "Vadapalani (Central Chennai)",
    "போரூர்": "Porur (West Chennai)",
    "பூந்தமல்லி": "Poonamallee (West Suburb)",
    "ஆலந்தூர்": "Alandur (South Chennai)",
    "சோழிங்கநல்லூர்": "Sholinganallur (OMR / South)",
    "குரோம்பேட்டை": "Chromepet / GH (South Suburb)",
    "பல்லாவரம்": "Pallavaram (South Suburb)",
    "திருவான்மியூர்": "Thiruvanmiyur (South Chennai)",
    "மெரினா": "Marina / Triplicane (Central)",
    "ஸ்டான்லி": "Royapuram / Stanley GH (North)",
    "ஓமந்தூரார்": "Triplicane / Omandurar GH (Central)",
    "ராயப்பேட்டை": "Royapettah / GH (Central)",
}

# ==============================================================================
# 2. HRI CLINICAL TRIGGERS, BLOCKLIST & DIRECT CHENNAI RSS FEEDS
# ==============================================================================

HEAT_TRIGGERS = [
    # Medical & Meteorological
    "heatstroke", "heat stroke", "sunstroke", "sun stroke", "heatwave", "heat wave",
    "heat exhaustion", "heat cramps", "heat rash", "hyperthermia", "dehydration", "dehydrated",
    # Everyday Chennai Journalism Words
    "heat", "hot", "sun", "sunny", "summer", "scorching", "sweltering", "blistering",
    "sizzling", "mercury", "temperature", "kathiri", "agni natchathiram",
    # Tamil Everyday & Clinical Words
    "வெயில்", "வெப்ப", "சூரிய", "நீர்ச்சத்து", "அனல்", "கோடை", "கத்திரி", "அக்னி நட்சத்திரம்"
]

IMPACT_TRIGGERS = [
    # Mortality & Emergency
    "die", "died", "death", "dead", "succumb", "claim", "claimed", "kills", "killed", "fatality",
    "hospital", "hospitalised", "hospitalized", "admitted", "icu", "emergency", "ambulance", "108",
    # Everyday Symptoms & Morbidity
    "faint", "fainted", "faints", "collapse", "collapsed", "collapses", "unconscious", "dizzy", "dizziness",
    "ill", "illness", "sick", "fever", "rash", "rashes", "prickly heat", "boils", "fatigue", "exhausted",
    "exhaustion", "cramps", "burn", "sunburn", "skin", "patients", "opd", "cases", "victim", "suffer",
    "suffering", "treatment", "ors", "iv fluid", "saline", "giddiness", "nausea", "vomiting",
    # Tamil Everyday Symptoms & Emergency Words
    "பலி", "உயிரிழ", "மரணம்", "இறப்பு", "மயங்கி", "மயக்கம்", "சுருண்டு",
    "மருத்துவமனை", "சிகிச்சை", "பாதிப்பு", "அனுமதி", "அவதி", "மயக்கமடைந்த",
    "காய்ச்சல்", "வேர்க்குரு", "கொப்புளம்", "சோர்வு", "வாந்தி", "தலைசுற்றல்", "நோயாளிகள்"
]

BLOCKLIST = [
    "bike collision", "road accident", "car crash", "drowned", "suicide", "murder",
    "food poisoning", "contaminated food", "waterborne", "dengue", "cholera", "malaria",
    "eye protection", "eyes need protection", "why your eyes", "commute stress",
    "build heatstroke wards", "ac beds set up", "adds beds", "no bus shelters",
    "shah rukh khan", "bollywood", "actor", "cricket", "ipl", "forecast", "school holiday",
    "ncrb", "across india", "across the country", "centre tells states", "21 states",
    "maharashtra", "mumbai", "pune", "nagpur", "jalgaon", "delhi", "ncr", "noida", "gurugram",
    "uttar pradesh", "lucknow", "rajasthan", "jaipur", "gujarat", "ahmedabad",
    "odisha", "bhubaneswar", "sundargarh", "bihar", "patna", "madhya pradesh", "bhopal",
    "telangana", "hyderabad", "andhra pradesh", "karnataka", "bengaluru", "kerala"
]

DIRECT_CHENNAI_FEEDS: Dict[str, Tuple[str, str]] = {
    "Daily Thanthi (தினத்தந்தி)": ("ta", urllib.parse.urlunparse(("https", "www." + "dailythanthi.com", "/feed", "", "", ""))),
    "Oneindia Tamil (ஒன்இந்தியா தமிழ்)": ("ta", urllib.parse.urlunparse(("https", "tamil." + "oneindia.com", "/rss/feeds/tamil-news-fb.xml", "", "", ""))),
    "The Hindu - Chennai": ("en", urllib.parse.urlunparse(("https", "www." + "thehindu.com", "/news/cities/chennai/feeder/default.rss", "", "", ""))),
    "New Indian Express - Chennai": ("en", urllib.parse.urlunparse(("https", "www." + "newindianexpress.com", "/cities/chennai/rssfeed/", "", "", ""))),
}

def generate_1day_chunks(start_date: date, end_date: date) -> List[Tuple[date, date]]:
    """Splits the date window into 1-day chunks to bypass Google News's 100-item cap."""
    chunks = []
    curr = start_date
    while curr <= end_date:
        chunks.append((curr, curr))
        curr += timedelta(days=1)
    return chunks

def _fetch_single_rss(lang: str, query_str: str, d_start: date, d_end: date) -> List[dict]:
    """Worker function to fetch a single Google News RSS feed safely."""
    hl = "ta-IN" if lang == "ta" else "en-IN"
    params = urllib.parse.urlencode({"q": query_str, "hl": hl, "gl": "IN", "ceid": f"IN:{lang}"})
    rss_url = urllib.parse.urlunparse(("https", "news." + "google.com", "/rss/search", "", params, ""))
    items = []
    try:
        feed = feedparser.parse(rss_url)
        for entry in feed.entries:
            link = entry.get("link", "")
            if not link:
                continue
            pub_struct = entry.get("published_parsed")
            pub_dt = datetime(*pub_struct[:6]) if pub_struct else datetime.min
            if pub_struct and not (d_start <= pub_dt.date() <= d_end):
                continue
            title = BeautifulSoup(entry.get("title", ""), "html.parser").get_text(" ", strip=True)
            desc = BeautifulSoup(entry.get("summary", ""), "html.parser").get_text(" ", strip=True)
            items.append({
                "lang": lang,
                "pub_dt": pub_dt,
                "published": pub_dt.strftime("%Y-%m-%d") if pub_struct else d_start.isoformat(),
                "source": entry.get("source", {}).get("title", "News Portal"),
                "url": link,
                "title": title,
                "text": f"{title}. {desc}".strip(),
            })
    except Exception:
        pass
    return items

def scan_chennai_hri_media(start_date: date, end_date: date) -> List[dict]:
    """
    Combines:
    1. 1-Day Automatic Chunking for Chennai (Parallelized via ThreadPoolExecutor)
    2. GDELT 2.0 Historical Doc API (Up to 250 English + 250 Tamil articles for Chennai)
    3. Direct Chennai & Tamil Regional Newspaper XML Feeds
    """
    seen_urls = set()
    raw_articles = []
    day_chunks = generate_1day_chunks(start_date, end_date)
    # 1. Build 1-Day Chunked Google News Queries for Chennai (Everyday + Clinical Terms)
    tasks = []
    for d_start, d_end in day_chunks:
        next_day = (d_end + timedelta(days=1)).isoformat()
        date_mod = f"after:{d_start.isoformat()} before:{next_day}"
        q1 = f'(heatstroke OR sunstroke OR dehydration OR "heat exhaustion") Chennai {date_mod}'
        q2 = f'(heat OR sun OR summer OR kathiri) (hospital OR patients OR faint OR collapse OR died) Chennai {date_mod}'
        q3 = f'(heat OR summer) (fever OR rash OR illness OR OPD OR "Stanley" OR "RGGGH") Chennai {date_mod}'
        tasks.append(("en", q1, d_start, d_end))
        tasks.append(("en", q2, d_start, d_end))
        tasks.append(("en", q3, d_start, d_end))

    # Broad Tamil Chennai Queries (No `after:` operator so Google returns full Tamil results; date-filtered in Python)
    for ta_q in [
        "வெயில் சென்னை",
        "வெயில் மயக்கம் சென்னை",
        "வெயில் மருத்துவமனை சென்னை",
        "வெயில் பலி சென்னை",
        "கத்திரி வெயில் சென்னை",
        "கோடை வெயில் பாதிப்பு சென்னை",
        "site:dailythanthi.com சென்னை வெயில்",
        "site:dinamalar.com சென்னை வெயில்",
        "site:dinakaran.com சென்னை வெயில்",
        "site:hindutamil.in சென்னை வெயில்",
    ]:
        tasks.append(("ta", ta_q, start_date, end_date))


    with ThreadPoolExecutor(max_workers=12) as executor:
        futures = [executor.submit(_fetch_single_rss, lang, q, ds, de) for lang, q, ds, de in tasks]
        for future in as_completed(futures):
            for item in future.result():
                if item["url"] not in seen_urls:
                    seen_urls.add(item["url"])
                    raw_articles.append(item)

    # 2. GDELT 2.0 Historical Doc API — Chennai English & Tamil (Up to 250 records each)
    gdelt_queries = [
        ("en", '(heatstroke OR sunstroke OR dehydration OR "heat wave" OR "heat exhaustion" OR "scorching heat") (Chennai OR Tambaram OR Ambattur OR Avadi OR Adyar)'),
        ("ta", 'sourcelang:tamil "சென்னை" (வெயில் OR வெப்ப OR "சூரிய தாக்கம்" OR நீர்ச்சத்து OR பலி)'),
    ]
    for g_lang, g_q in gdelt_queries:
        g_params = urllib.parse.urlencode({
            "query": g_q,
            "mode": "ArtList",
            "maxrecords": 250,
            "format": "json",
            "startdatetime": start_date.strftime("%Y%m%d000000"),
            "enddatetime": end_date.strftime("%Y%m%d235959"),
        })
        g_url = urllib.parse.urlunparse(("https", "api." + "gdeltproject.org", "/api/v2/doc/doc", "", g_params, ""))
        try:
            resp = requests.get(g_url, timeout=15)
            if resp.status_code == 200:
                for art in resp.json().get("articles", []):
                    link = art.get("url", "")
                    if not link or link in seen_urls:
                        continue
                    seen_urls.add(link)
                    title = art.get("title", "")
                    seen_dt_str = art.get("seendate", "")
                    pub_dt = datetime.strptime(seen_dt_str[:8], "%Y%m%d") if len(seen_dt_str) >= 8 else datetime.min
                    raw_articles.append({
                        "lang": g_lang,
                        "pub_dt": pub_dt,
                        "published": pub_dt.strftime("%Y-%m-%d") if pub_dt != datetime.min else "",
                        "source": art.get("domain", "GDELT Archive"),
                        "url": link,
                        "title": title,
                        "text": title,
                    })
        except Exception:
            continue

    # 3. Direct Chennai & Tamil Newspaper XML Feeds
    if end_date >= date.today() - timedelta(days=7):
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        for portal_name, (feed_lang, direct_url) in DIRECT_CHENNAI_FEEDS.items():
            try:
                resp = requests.get(direct_url, headers=headers, timeout=8)
                if resp.status_code != 200:
                    continue
                direct_feed = feedparser.parse(resp.content)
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
                        "lang": feed_lang,
                        "pub_dt": pub_dt,
                        "published": pub_dt.strftime("%Y-%m-%d"),
                        "source": portal_name,
                        "url": link,
                        "title": title,
                        "text": f"{title}. {desc}".strip(),
                    })
            except Exception:
                continue


    st.session_state["raw_scanned"] = len(raw_articles)
    records = []

    for art in raw_articles:
        text_raw = art["text"]
        text_lower = text_raw.lower()

        if any(bad in text_lower for bad in BLOCKLIST):
            continue
        if not (any(h in text_lower for h in HEAT_TRIGGERS) and any(i in text_lower for i in IMPACT_TRIGGERS)):
            continue

        matched_zone = None
        for loc_en in sorted(CHENNAI_LOCALITIES_EN.keys(), key=len, reverse=True):
            if re.search(rf"\b{re.escape(loc_en)}\b", text_lower):
                zone_label = CHENNAI_LOCALITIES_EN[loc_en]
                if zone_label != "Chennai (General)":
                    matched_zone = zone_label
                    break
                matched_zone = zone_label

        if not matched_zone or matched_zone == "Chennai (General)":
            for loc_ta, zone_label in CHENNAI_LOCALITIES_TA.items():
                if loc_ta in text_raw:
                    if zone_label != "Chennai (General)":
                        matched_zone = zone_label
                        break
                    matched_zone = zone_label

        if not matched_zone:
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

        records.append({
            "Sort_DT": art["pub_dt"],
            "Date": art["published"],
            "Chennai_Zone": matched_zone,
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

    corpus = [f"{r['Chennai_Zone']} {r['HRI_Category']} {r['Outcome']} {r['Headline']}" for r in records]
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
                    if not visited[nxt] and sim_matrix[curr][nxt] >= 0.45:
                        visited[nxt] = True
                        stack.append(nxt)

    return records

# ==============================================================================
# 3. STREAMLIT UI — CHENNAI HRI MEDIA SCANNER
# ==============================================================================

st.title("🌡️ Chennai Heat-Related Illness (HRI) Media Scanner")
st.caption("Greater Chennai Corporation (GCC) Zone, Suburb & Hospital Bilingual Surveillance (Tamil + English)")

today = date.today()
three_years_ago = today - timedelta(days=3 * 365)

with st.sidebar:
    st.header("🔍 Chennai Surveillance Window")
    preset = st.selectbox(
        "Quick Presets",
        [
            "Custom Date Range",
            "Last 14 Days (Live)",
            "Summer 2026 (Mar 1 – Jun 30, 2026)",
            "Summer 2025 (Mar 1 – Jun 30, 2025)",
            "Summer 2024 (Mar 1 – Jun 30, 2024)",
        ]
    )

    if preset == "Last 14 Days (Live)":
        def_start, def_end = today - timedelta(days=14), today
    elif preset == "Summer 2026 (Mar 1 – Jun 30, 2026)":
        def_start, def_end = date(2026, 3, 1), min(date(2026, 6, 30), today)
    elif preset == "Summer 2025 (Mar 1 – Jun 30, 2025)":
        def_start, def_end = date(2025, 3, 1), date(2025, 6, 30)
    elif preset == "Summer 2024 (Mar 1 – Jun 30, 2024)":
        def_start, def_end = date(2024, 3, 1), date(2024, 6, 30)
    else:
        def_start, def_end = today - timedelta(days=30), today

    date_range = st.date_input(
        "Select Date Window (Up to 3 Years Back)",
        value=(def_start, def_end),
        min_value=three_years_ago,
        max_value=today,
    )
    start_dt, end_dt = date_range if isinstance(date_range, tuple) and len(date_range) == 2 else (date_range, date_range)

    if (end_dt - start_dt).days > 45:
        st.warning("⚠️ For windows > 45 days, 1-day RSS chunking may take longer; GDELT historical archive will cover the full range.")

    if st.button("🚀 Scan Chennai HRI Media", type="primary", use_container_width=True):
        with st.spinner(f"Scanning Chennai Tamil & English media ({start_dt} to {end_dt})..."):
            st.session_state["chennai_hri"] = scan_chennai_hri_media(start_dt, end_dt)

news_list = st.session_state.get("chennai_hri", [])
df = pd.DataFrame(news_list) if news_list else pd.DataFrame()

if "raw_scanned" in st.session_state:
    st.caption(f"Scanned **{st.session_state['raw_scanned']}** unique Chennai articles across 1-Day RSS Chunks, GDELT Archive & Direct Portals (`{start_dt}` to `{end_dt}`).")

ta_count = int((df["Language"] == "Tamil").sum()) if not df.empty else 0
en_count = int((df["Language"] == "English").sum()) if not df.empty else 0

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Unique Chennai HRI Events", df["Cluster_ID"].nunique() if not df.empty else 0)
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
        st.markdown("**By Chennai Zone / Suburb**")
        st.bar_chart(df.groupby("Chennai_Zone")["Count"].sum().sort_values(ascending=False))
    with ch3:
        st.markdown("**By News Source**")
        st.bar_chart(df["Source"].value_counts())

    cols = ["Date", "Cluster_ID", "Chennai_Zone", "HRI_Category", "Outcome", "Count", "Language", "Source", "Headline", "URL"]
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
        "📥 Export Chennai HRI Media Report (CSV)",
        data=edited_df.to_csv(index=False).encode("utf-8"),
        file_name=f"chennai_hri_media_{start_dt}_{end_dt}.csv",
        mime="text/csv"
    )
else:
    st.info("Select a **Date Window** in the sidebar and click **Scan Chennai HRI Media**.")
