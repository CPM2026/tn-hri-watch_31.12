# app.py
import os
import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
from pipeline import run_full_pipeline
from weather_service import fetch_all_tn_districts_weather, compute_sapcchh_alert_tier

st.set_page_config(page_title="TN HRI Health Sentinel", page_icon="🌡️", layout="wide")

st.title("🌡️ Tamil Nadu Heat-Related Illness (HRI) Sentinel AI")
st.caption("NCDC Health Sentinel NLP + TN SAPCCHH (2022–27) Real-Time Surveillance & Early Warning")

# Load weather once on startup (cached for 30 mins)
@st.cache_data(ttl=1800)
def get_cached_weather():
    return fetch_all_tn_districts_weather()

weather_map = get_cached_weather()

# Sidebar
with st.sidebar:
    st.header("⚙️ Surveillance Controls")
    provider = st.selectbox("LLM Provider", ["OpenAI (GPT-4o-mini)", "Groq (Llama-3.1-8B)"])
    default_key = st.secrets.get("LLM_API_KEY", "") if hasattr(st, "secrets") else ""
    api_key = st.text_input("API Key", value=default_key, type="password")

    base_url = "https://groq.com" if provider.startswith("Groq") else None
    model_name = "llama-3.1-8b-instant" if provider.startswith("Groq") else "gpt-4o-mini"

    st.divider()
    st.markdown("**TN SAPCCHH Alert Tiers:**")
    st.markdown("🟢 **Green:** Below threshold\n🟡 **Yellow:** ≥ Threshold or HRI case\n🟠 **Orange:** ≥2 heatwave days / Severe\n🔴 **Red:** Prolonged severe heatwave")

tab1, tab2, tab3, tab4 = st.tabs([
    "🗺️ TN District Heat Risk Map",
    "📡 Live Media & Weather Scanner",
    "🧪 Test Custom Headline",
    "📜 Scheduled Cron History (GitHub Log)"
])

# --- TAB 1: INTERACTIVE FOLIUM DISTRICT RISK MAP ---
with tab1:
    st.subheader("Real-Time Tamil Nadu District Heat Risk & HRI Cluster Map")
    events = st.session_state.get("hri_events", [])
    hri_by_district = {}
    for ev in events:
        d = ev["District"]
        hri_by_district[d] = hri_by_district.get(d, 0) + ev["Count"]

    tn_map = folium.Map(location=[10.85, 78.65], zoom_start=7, tiles="CartoDB positron")

    for dist, info in weather_map.items():
        has_hri = dist in hri_by_district
        today_t = info["today_max_c"]
        yest_t = info["yesterday_max_c"]
        thresh = info["threshold_c"]

        if today_t is not None:
            tier, color = compute_sapcchh_alert_tier(today_t, yest_t or today_t, thresh, has_media_hri=has_hri)
        else:
            tier, color = ("Yellow", "#fcbf49") if has_hri else ("Green", "#2b9348")

        popup_html = f"""
        <b>{dist} District ({info['zone']})</b><br>
        SAPCCHH Alert Tier: <b>{tier}</b><br>
        Today Max Temp: <b>{today_t}°C</b> (Threshold: {thresh}°C)<br>
        Active Media HRI Cases/Deaths: <b>{hri_by_district.get(dist, 0)}</b>
        """
        folium.CircleMarker(
            location=[info["lat"], info["lon"]],
            radius=13 if has_hri else 8,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.8,
            popup=folium.Popup(popup_html, max_width=260),
            tooltip=f"{dist}: {today_t}°C ({tier})"
        ).add_to(tn_map)

    st_folium(tn_map, width=1100, height=520)

# --- TAB 2: LIVE MEDIA + WEATHER SCANNER ---
with tab2:
    st.subheader("Live Bilingual News + Open-Meteo Cross-Verification")
    if st.button("🚀 Run Live Surveillance Scan", type="primary", disabled=not api_key):
        with st.spinner("Scanning Tamil/English news, translating, extracting HRI events & matching live temperatures..."):
            results, updated_weather = run_full_pipeline(
                api_key=api_key, base_url=base_url, model=model_name, weather_map=weather_map
            )
            st.session_state["hri_events"] = results

    events = st.session_state.get("hri_events", [])
    if events:
        df = pd.DataFrame(events)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Unique Event Clusters", df["Cluster_ID"].nunique())
        c2.metric("Suspected HRI Cases", int(df[df["Incident"] == "case"]["Count"].sum()))
        c3.metric("Suspected Heat Deaths", int(df[df["Incident"] == "death"]["Count"].sum()))
        c4.metric("Orange/Red Alert Districts", df[df["SAPCCHH_Alert_Tier"].isin(["Orange", "Red"])]["District"].nunique())

        cols = [
            "Cluster_ID", "SAPCCHH_Alert_Tier", "District", "HUD", "DDHS_Nodal_Officer",
            "Live_Max_Temp_C", "IMD_Threshold_C", "Condition", "Incident", "Count",
            "Vulnerable_Group", "Language", "Source", "URL"
        ]
        edited_df = st.data_editor(
            df[cols],
            use_container_width=True,
            column_config={"URL": st.column_config.LinkColumn("Source")},
            num_rows="dynamic"
        )
        st.download_button(
            "📥 Download Verified CSV for IDSP / State Nodal Officer",
            data=edited_df.to_csv(index=False).encode("utf-8"),
            file_name="tn_hri_verified_alerts.csv",
            mime="text/csv"
        )
    else:
        st.info("Enter your API key in the sidebar and click **Run Live Surveillance Scan**.")

# --- TAB 3: CUSTOM HEADLINE TESTER ---
with tab3:
    st.subheader("Test Bilingual Extraction & Live Weather Cross-Check")
    sample_ta = "வேலூர்: வெயில் தாக்கம் காரணமாக 42 டிகிரி செல்சியஸ் வெப்பத்தில் வேலை செய்த கட்டடத் தொழிலாளி மயங்கி விழுந்து உயிரிழப்பு."
    lang_choice = st.radio("Language", ["ta", "en"], format_func=lambda x: "Tamil (தமிழ்)" if x == "ta" else "English")
    text_input = st.text_area("Headline & Summary", value=sample_ta if lang_choice == "ta" else "")

    if st.button("Extract & Cross-Check Weather", disabled=not api_key):
        custom = [{"lang": lang_choice, "source": "Manual Test", "url": "https://example.com", "original_text": text_input}]
        with st.spinner("Analyzing..."):
            test_res, _ = run_full_pipeline(api_key=api_key, base_url=base_url, model=model_name, custom_articles=custom, weather_map=weather_map)
        if test_res:
            st.success("Actionable TN HRI Event Extracted & Enriched with Live Weather:")
            st.json(test_res[0])
        else:
            st.warning("Filtered out (not an actionable Tamil Nadu heat-related illness event).")

# --- TAB 4: GITHUB ACTIONS CRON LOG VIEWER ---
with tab4:
    st.subheader("Automated Daily 8:00 AM IST Cron Log (`data/alerts_log.csv`)")
    if os.path.exists("data/alerts_log.csv"):
        hist_df = pd.read_csv("data/alerts_log.csv")
        st.dataframe(hist_df, use_container_width=True)
    else:
        st.info("No scheduled cron logs yet. Once GitHub Actions runs at 8:00 AM IST, daily alerts will appear here automatically.")
