import os
import glob
import time
import random
import urllib.parse
from datetime import datetime, timedelta
import requests
import feedparser
import pandas as pd
import streamlit as st

st.set_page_config(page_title="TN Heat-Illness Day & District Scanner", layout="wide")
os.makedirs("data", exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}

TN_DISTRICTS = {
    "Ariyalur": ["ariyalur", "அரியலூர்"],
    "Chengalpattu": ["chengalpattu", "chengalpet", "செங்கல்பட்டு"],
    "Chennai": ["chennai", "madras", "சென்னை"],
    "Coimbatore": ["coimbatore", "kovai", "கோவை", "கோயம்புத்தூர்"],
    "Cuddalore": ["cuddalore", "கடலூர்"],
    "Dharmapuri": ["dharmapuri", "தர்மபுரி"],
    "Dindigul": ["dindigul", "திண்டுக்கல்"],
    "Erode": ["erode", "ஈரோடு"],
    "Kallakurichi": ["kallakurichi", "கள்ளக்குறிச்சி"],
    "Kancheepuram": ["kancheepuram", "kanchipuram", "காஞ்சிபுரம்"],
    "Kanniyakumari": ["kanniyakumari", "kanyakumari", "nagercoil", "கன்னியாகுமரி", "நாகர்கோவில்"],
    "Karur": ["karur", "கரூர்"],
    "Krishnagiri": ["krishnagiri", "hosur", "கிருஷ்ணகிரி", "ஓசூர்"],
    "Madurai": ["madurai", "மதுரை"],
    "Mayiladuthurai": ["mayiladuthurai", "மயிலாடுதுறை"],
    "Nagapattinam": ["nagapattinam", "நாகப்பட்டினம்"],
    "Namakkal": ["namakkal", "நாமக்கல்"],
    "Nilgiris": ["nilgiris", "ooty", "udhagamandalam", "நீலகிரி", "ஊட்டி"],
    "Perambalur": ["perambalur", "பெரம்பலூர்"],
    "Pudukkottai": ["pudukkottai", "புதுக்கோட்டை"],
    "Ramanathapuram": ["ramanathapuram", "ramnad", "ராமநாதபுரம்"],
    "Ranipet": ["ranipet", "ராணிப்பேட்டை"],
    "Salem": ["salem", "சேலம்"],
    "Sivaganga": ["sivaganga", "sivagangai", "சிவகங்கை"],
    "Tenkasi": ["tenkasi", "தென்காசி"],
    "Thanjavur": ["thanjavur", "tanjore", "தஞ்சாவூர்"],
    "Theni": ["theni", "தேனி"],
    "Thoothukudi": ["thoothukudi", "tuticorin", "தூத்துக்குடி"],
    "Tiruchirappalli": ["tiruchirappalli", "trichy", "திருச்சி", "திருச்சிராப்பள்ளி"],
    "Tirunelveli": ["tirunelveli", "nellai", "திருநெல்வேலி"],
    "Tirupathur": ["tirupathur", "திருப்பத்தூர்"],
    "Tiruppur": ["tiruppur", "tirupur", "திருப்பூர்"],
    "Tiruvallur": ["tiruvallur", "thiruvallur", "திருவள்ளூர்"],
    "Tiruvannamalai": ["tiruvannamalai", "திருவண்ணாமலை"],
    "Tiruvarur": ["tiruvarur", "thiruvarur", "திருவாரூர்"],
    "Vellore": ["vellore", "வேலூர்"],
    "Viluppuram": ["viluppuram", "villupuram", "விழுப்புரம்"],
    "Virudhunagar": ["virudhunagar", "sivakasi", "விருதுநகர்", "சிவகாசி"],
}

def extract_districts(text):
    text_lower = text.lower()
    matched = [dist for dist, aliases in TN_DISTRICTS.items() if any(a in text_lower for a in aliases)]
    return ", ".join(matched) if matched else "Statewide / Unspecified"

def build_year_windows(year):
    windows = [(f"{year}-01-01", f"{year}-03-01", "Bi-Monthly")]

    cur, end_mar = datetime(year, 3, 1), datetime(year, 4, 1)
    while cur < end_mar:
        nxt = min(cur + timedelta(days=7), end_mar)
        windows.append((cur.strftime("%Y-%m-%d"), nxt.strftime("%Y-%m-%d"), "Weekly"))
        cur = nxt

    cur, end_may = datetime(year, 4, 1), datetime(year, 6, 1)
    while cur < end_may:
        nxt = cur + timedelta(days=1)
        windows.append((cur.strftime("%Y-%m-%d"), nxt.strftime("%Y-%m-%d"), "Daily"))
        cur = nxt

    cur, end_jul = datetime(year, 6, 1), datetime(year, 8, 1)
    while cur < end_jul:
        nxt = min(cur + timedelta(days=7), end_jul)
        windows.append((cur.strftime("%Y-%m-%d"), nxt.strftime("%Y-%m-%d"), "Weekly"))
        cur = nxt

    windows.append((f"{year}-08-01", f"{year}-10-01", "Bi-Monthly"))
    windows.append((f"{year}-10-01", f"{year}-12-01", "Bi-Monthly"))
    windows.append((f"{year}-12-01", f"{year + 1}-01-01", "Bi-Monthly"))
    return windows

def fetch_window(start_d, end_d, tier, lang="en"):
    if lang == "en":
        base_q = '(heatstroke OR "heat stroke" OR sunstroke OR "heat exhaustion" OR "heat-related" OR "ex-gratia") "Tamil Nadu"'
        params = "hl=en-IN&gl=IN&ceid=IN:en"
    else:
        base_q = '(வெப்பவாதம் OR "வெப்ப வாதம்" OR "வெயில் தாக்கி" OR "வெயிலுக்கு பலி" OR "வெப்ப அலை") தமிழ்நாடு'
        params = "hl=ta&gl=IN&ceid=IN:ta"

    full_q = f"{base_q} after:{start_d} before:{end_d}"
    url = f"https://google.com{urllib.parse.quote(full_q)}&{params}"

    rows = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        if resp.status_code == 429:
            time.sleep(45)
            resp = requests.get(url, headers=HEADERS, timeout=15)

        if resp.status_code == 200:
            parsed = feedparser.parse(resp.content)
            for entry in parsed.entries:
                title = entry.get("title", "").strip()
                pub = entry.get("published_parsed")
                day_str = time.strftime("%Y-%m-%d", pub) if pub else start_d
                rows.append({
                    "date": day_str,
                    "tier": tier,
                    "district": extract_districts(title),
                    "language": "English" if lang == "en" else "Tamil",
                    "source": entry.get("source", {}).get("title", "Google News"),
                    "title": title,
                    "link": entry.get("link", "").strip(),
                })
    except Exception:
        pass
    return rows

def build_and_save_year(year, events_list):
    raw_file = f"data/tn_heat_news_{year}.csv"
    matrix_file = f"data/tn_daily_district_matrix_{year}.csv"

    final_df = (
        pd.DataFrame(events_list)
        .drop_duplicates(subset=["title"])
        .sort_values("date", ascending=False)
        if events_list else pd.DataFrame(columns=["date", "tier", "district", "language", "source", "title", "link"])
    )
    final_df.to_csv(raw_file, index=False, encoding="utf-8-sig")

    if final_df.empty:
        daily_counts = pd.DataFrame(columns=["date", "district", "article_count", "headlines", "links"])
    else:
        exploded = final_df.copy()
        exploded["district"] = exploded["district"].str.split(", ")
        exploded = exploded.explode("district")
        daily_counts = (
            exploded.groupby(["date", "district"])
            .agg(
                article_count=("title", "count"),
                headlines=("title", " | ".join),
                links=("link", " | ".join),
            )
            .reset_index()
        )

    all_dates = pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="D").strftime("%Y-%m-%d")
    all_districts = list(TN_DISTRICTS.keys()) + ["Statewide / Unspecified"]

    grid = pd.MultiIndex.from_product([all_dates, all_districts], names=["date", "district"]).to_frame(index=False)
    matrix = grid.merge(daily_counts, on=["date", "district"], how="left")
    matrix["article_count"] = matrix["article_count"].fillna(0).astype(int)
    matrix["headlines"] = matrix["headlines"].fillna("")
    matrix["links"] = matrix["links"].fillna("")
    matrix.to_csv(matrix_file, index=False, encoding="utf-8-sig")

def run_interactive_backfill(year):
    windows = build_year_windows(year)
    all_events = []
    progress_bar = st.progress(0, text=f"Starting {year} tiered scan (0/{len(windows)})...")

    for idx, (start_d, end_d, tier) in enumerate(windows, 1):
        for lang in ["en", "ta"]:
            all_events.extend(fetch_window(start_d, end_d, tier, lang))
            time.sleep(random.uniform(2.5, 4.0))

        progress_bar.progress(
            idx / len(windows),
            text=f"Scanning {year}: {start_d} ({tier}) — {len(all_events)} raw hits collected"
        )

        # Checkpoint save every 15 windows
        if idx % 15 == 0:
            build_and_save_year(year, all_events)

    build_and_save_year(year, all_events)
    progress_bar.empty()
    unique_count = len(pd.DataFrame(all_events).drop_duplicates(subset=["title"])) if all_events else 0
    st.success(f"Completed {year} scan! Saved {unique_count} unique articles.")

# --- UI LAYOUT ---
st.title("Tamil Nadu Heat-Related Illness Scanner (Day-Wise & District-Wise)")

with st.sidebar:
    st.header("1. Fetch / Update Data")
    fetch_year = st.selectbox("Year to Scan", [2026, 2025, 2024, 2023, 2022])
    if st.button(f"Run 1-Year Tiered Scan ({fetch_year})", type="primary"):
        run_interactive_backfill(fetch_year)

    st.divider()
    st.header("2. Filter Saved Data")

event_files = sorted(glob.glob("data/tn_heat_news_*.csv"))
matrix_files = sorted(glob.glob("data/tn_daily_district_matrix_*.csv"))

if not matrix_files:
    st.info("No data saved yet. Select **2026** in the sidebar and click **Run 1-Year Tiered Scan (2026)** (~8 mins) to generate your first dataset.")
    st.stop()

events_df = pd.concat([pd.read_csv(f) for f in event_files], ignore_index=True) if event_files else pd.DataFrame()
matrix_df = pd.concat([pd.read_csv(f) for f in matrix_files], ignore_index=True)

avail_years = sorted(matrix_df["date"].astype(str).str[:4].unique().tolist(), reverse=True)
sel_year = st.sidebar.selectbox("View Year", avail_years)
sel_dist = st.sidebar.selectbox("Filter District", ["All"] + sorted(matrix_df["district"].unique().tolist()))

year_matrix = matrix_df[matrix_df["date"].astype(str).str.startswith(sel_year)].copy()
year_events = events_df[events_df["date"].astype(str).str.startswith(sel_year)].copy() if not events_df.empty else pd.DataFrame()

if sel_dist != "All":
    year_matrix = year_matrix[year_matrix["district"] == sel_dist]
    if not year_events.empty:
        year_events = year_events[year_events["district"].str.contains(sel_dist, na=False)]

c1, c2, c3 = st.columns(3)
c1.metric("Unique News Articles", len(year_events))
c2.metric("Active District-Days", int((year_matrix["article_count"] > 0).sum()))
c3.metric("Total Calendar Rows", f"{len(year_matrix):,}")

tab1, tab2 = st.tabs(["Incident News Feed", "Day-Wise × District-Wise Matrix"])

with tab1:
    if not year_events.empty:
        st.dataframe(
            year_events[["date", "district", "language", "source", "title", "link"]],
            column_config={"link": st.column_config.LinkColumn("Source Link", display_text="Open")},
            use_container_width=True,
            hide_index=True,
        )
        st.download_button(
            f"Download {sel_year} Incident Log (CSV)",
            year_events.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"tn_heat_incidents_{sel_year}.csv",
        )
    else:
        st.write("No matching news incidents found for this filter.")

with tab2:
    st.dataframe(year_matrix, use_container_width=True, hide_index=True)
    st.download_button(
        f"Download {sel_year} Complete Day × District Matrix (CSV)",
        year_matrix.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"tn_daily_district_matrix_{sel_year}.csv",
    )
